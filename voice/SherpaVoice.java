package site.arnavigator.spell;

import android.app.Activity;
import android.content.Context;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import com.k2fsa.sherpa.onnx.LibraryLoader;
import java.io.*;
import java.util.concurrent.ArrayBlockingQueue;

// One recorder per lab. No speech service, network or audio files.
public final class SherpaVoice {
    private static final Object owner = new Object();
    private static final int RATE=16000;
    private final ArrayBlockingQueue<String> cues=new ArrayBlockingQueue<>(16);
    private final ArrayBlockingQueue<String> highlights=new ArrayBlockingQueue<>(8);
    private volatile boolean stopped;
    private Thread worker;
    private volatile long levelAt;
    private volatile float rms;

    // 40 ms windows from the same recorder as the keyword decoder.
    public float level() {
        return stopped || android.os.SystemClock.elapsedRealtime()-levelAt>125 ? 0f : rms;
    }

    public String poll() {
        String primary=cues.poll();
        return primary!=null ? primary : highlights.poll();
    }
    public void start(Activity activity,String words,float[] thresholds) {
        start(activity,words,thresholds,"");
    }
    public void start(Activity activity,String words,float[] thresholds,String tokens) {
        if (worker!=null) return;
        Context context=activity.getApplicationContext();
        worker=new Thread(() -> {
            synchronized (owner) {
                if (!stopped) run(context,words,thresholds,tokens);
            }
        },"Spell-Sherpa");
        worker.start();
    }

    public void stop() {
        stopped=true;
        cues.clear();
        highlights.clear();
    }

    // The complete-command path never waits for optional visual inference. A slow
    // device drops old visual frames instead of accumulating delayed highlights.
    private final class Preview implements AutoCloseable, Runnable {
        private final File model;
        private final String tokens;
        private final float[][] ring=new float[6][640];
        private final Thread thread=new Thread(this,"Spell-Sherpa-Words");
        private int head, count, generation;
        private boolean closed;

        Preview(File dir,String words) {
            model=dir;
            tokens=words;
            thread.setPriority(Thread.NORM_PRIORITY-1);
            thread.start();
        }

        synchronized void offer(float[] frame) {
            if (closed) return;
            if (count==ring.length) clear();
            System.arraycopy(frame,0,ring[(head+count)%ring.length],0,frame.length);
            count++;
            notify();
        }

        synchronized void clear() {
            count=0;
            generation++;
            highlights.clear();
        }

        @Override public void run() {
            try (SpellWords detector=new SpellWords(model,tokens.split("\n"))) {
                float[] frame=new float[640];
                int seen=0;
                while (true) {
                    int current;
                    synchronized (this) {
                        while (!closed && count==0) wait();
                        if (closed) return;
                        current=generation;
                        System.arraycopy(ring[head],0,frame,0,frame.length);
                        head=(head+1)%ring.length;
                        count--;
                    }
                    if (current!=seen) {
                        detector.nextSample();
                        seen=current;
                    }
                    String match=detector.accept(frame);
                    synchronized (this) {
                        if (match!=null && current==generation && !closed && !stopped)
                            highlights.offer("word:"+match);
                    }
                }
            } catch (InterruptedException interrupted) {
                Thread.currentThread().interrupt();
            } catch (IOException|RuntimeException|LinkageError unavailable) {
                // Optional visual feedback must not disable actual voice commands.
            } finally {
                synchronized (this) { closed=true; clear(); }
            }
        }

        @Override public void close() {
            synchronized (this) { closed=true; clear(); notify(); }
            // Only the recorder's worker joins, never the Unity thread. The next
            // recorder may refresh the shared model files once this one exits.
            try { thread.join(); }
            catch (InterruptedException interrupted) { Thread.currentThread().interrupt(); }
        }
    }

    private void run(Context context,String words,float[] thresholds,String tokens) {
        Preview preview=null;
        AudioRecord mic=null;
        String error="model";
        try {
            System.loadLibrary("sherpa-onnx-jni");
            LibraryLoader.setAutoLoadEnabled(false);
            File dir=new File(context.getCacheDir(),"spell-kws");
            if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("model cache");
            // Refresh files on each opt-in so an APK update never uses an old model.
            byte[] buffer=new byte[32768];
            for (String file:new String[]{"encoder.onnx","decoder.onnx","joiner.onnx","tokens.txt","scores.txt","aliases.txt"}) {
                if (stopped) return;
                try (InputStream input=context.getAssets().open("spell-kws/"+file);
                     OutputStream output=new FileOutputStream(new File(dir,file))) {
                    int n;
                    while ((n=input.read(buffer))!=-1) output.write(buffer,0,n);
                }
            }
            String[] phrases=words.split("\n");
            try (SpellKeywords decoder=new SpellKeywords(dir,phrases,thresholds)) {
                if (stopped) return;
                error="3";
                int minimum=AudioRecord.getMinBufferSize(RATE,AudioFormat.CHANNEL_IN_MONO,AudioFormat.ENCODING_PCM_16BIT);
                if (minimum<=0) throw new IllegalStateException();
                mic=new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,RATE,AudioFormat.CHANNEL_IN_MONO,
                    AudioFormat.ENCODING_PCM_16BIT,Math.max(minimum*2,16000));
                if (mic.getState()!=AudioRecord.STATE_INITIALIZED || stopped) {
                    if (!stopped) cues.offer("error:3");
                    return;
                }
                mic.startRecording();
                if (mic.getRecordingState()!=AudioRecord.RECORDSTATE_RECORDING) throw new IllegalStateException();
                cues.offer("listening");
                if (tokens!=null && !tokens.isEmpty()) preview=new Preview(dir,tokens);
                short[] pcm=new short[640];
                float[] audio=new float[640];
                int offset=0;
                long lastPulse=0;
                boolean quiet=true;
                while (!stopped) {
                    int n=mic.read(pcm,offset,pcm.length-offset);
                    if (n<=0) throw new IllegalStateException();
                    offset+=n;
                    if (offset<pcm.length) continue;
                    offset=0;
                    float energy=0;
                    for (int i=0;i<pcm.length;i++) {
                        audio[i]=pcm[i]/32768f;
                        energy+=audio[i]*audio[i];
                    }
                    float mean=energy/pcm.length;
                    long now=android.os.SystemClock.elapsedRealtime();
                    rms=(float)Math.sqrt(mean);
                    levelAt=now;
                    if (quiet && mean>.01f && now-lastPulse>700) {
                        cues.offer("pulse");
                        lastPulse=now;
                    }
                    quiet=mean<.0005f;
                    int match=decoder.accept(audio);
                    if (!stopped && match>=0 && match<phrases.length) {
                        if (preview!=null) preview.clear();
                        cues.offer("final:1:"+phrases[match]);
                    } else if (preview!=null && !stopped) {
                        preview.offer(audio);
                    }
                }
            }
        } catch (SecurityException denied) {
            cues.offer("error:9");
        } catch (LinkageError|RuntimeException|IOException failure) {
            cues.offer("error:"+error);
        } finally {
            if (mic!=null) {
                try { mic.stop(); } catch(IllegalStateException ignored) {}
                mic.release();
            }
            if (preview!=null) preview.close();
        }
    }
}
