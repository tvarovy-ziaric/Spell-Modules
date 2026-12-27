package site.arnavigator.spell;

import android.app.Activity;
import android.content.Intent;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.*;
import java.util.ArrayList;
import java.util.concurrent.ArrayBlockingQueue;

// No network fallback, no audio buffers or recordings retained.
public final class LocalVoice implements RecognitionListener {
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ArrayBlockingQueue<String> cues = new ArrayBlockingQueue<>(32);
    private final Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
    private SpeechRecognizer recognizer;
    private boolean running;
    private int failures;
    private long pulse;
    public String poll() { return cues.poll(); }
    public void start(Activity activity) {
        ui.post(() -> {
            if (running) return;
            try {
                if (Build.VERSION.SDK_INT < 31 || !SpeechRecognizer.isOnDeviceRecognitionAvailable(activity)) {
                    cues.offer("error:offline"); return;
                }
                recognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(activity);
                recognizer.setRecognitionListener(this);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                intent.putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true);
                intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS,true);
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE,"sk-SK");
                running = true;
                listen();
            } catch (RuntimeException unavailable) { cues.offer("error:offline"); close(); }
        });
    }
    private void listen() {
        if (!running) return;
        try { recognizer.startListening(intent); }
        catch (RuntimeException e) { cues.offer("error:offline"); close(); }
    }
    private void close() {
        running=false;
        ui.removeCallbacksAndMessages(null);
        if (recognizer != null) { recognizer.destroy(); recognizer = null; }
    }
    public void stop() { ui.post(this::close); }
    private void read(Bundle data, boolean confirmed) {
        if (!running || data == null) return;
        ArrayList<String> values = data.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        if (values == null || values.isEmpty()) return;
        float[] scores = data.getFloatArray(SpeechRecognizer.CONFIDENCE_SCORES);
        float score = scores != null && scores.length > 0 && scores[0] >= 0 ? scores[0] : 1f;
        cues.offer((confirmed?"final:":"partial:")+score+":"+values.get(0));
    }
    public void onResults(Bundle b) { read(b,true); failures=0; if(running) ui.postDelayed(this::listen,120); }
    public void onPartialResults(Bundle b) { read(b,false); }
    public void onBeginningOfSpeech() { cues.offer("begin"); }
    public void onError(int code) {
        if (!running) return;
        if (code != SpeechRecognizer.ERROR_NO_MATCH && code != SpeechRecognizer.ERROR_SPEECH_TIMEOUT) {
            if (++failures >= 3 || code == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS || code == 12 || code == 13) {
                cues.offer("error:"+code); close(); return;
            }
        }
        ui.postDelayed(this::listen, failures == 0 ? 200 : 1000);
    }
    public void onRmsChanged(float db) {
        long now = android.os.SystemClock.elapsedRealtime();
        if (running && db > 9 && now - pulse > 700) { pulse = now; cues.offer("pulse"); }
    }
    public void onReadyForSpeech(Bundle b) { cues.offer("listening"); }
    public void onBufferReceived(byte[] bytes) {}
    public void onEndOfSpeech() {}
    public void onEvent(int type,Bundle b) {}
}
