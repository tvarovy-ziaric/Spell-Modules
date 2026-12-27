package site.arnavigator.spell;

import com.k2fsa.sherpa.onnx.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.*;

// Same CPU decoder on Android and in the host audio regression test.
public final class SpellKeywords implements AutoCloseable {
    private final Map<String,Float> scores = new HashMap<>();
    private int longest;
    private KeywordSpotter detector;
    private OnlineStream stream;

    // Viterbi segmentation with the exported SentencePiece unigram scores.
    String pieces(String phrase) {
        String normalized = Normalizer.normalize(phrase, Normalizer.Form.NFD)
            .replaceAll("\\p{M}+", "").toUpperCase(Locale.ROOT).replace('-', ' ').trim();
        if (!normalized.matches("[A-Z ]+")) return "";
        String value = "▁" + normalized.replaceAll(" +","▁");
        int n=value.length();
        double[] best = new double[n+1];
        Arrays.fill(best,Double.NEGATIVE_INFINITY);
        best[0]=0;
        int[] from = new int[n+1];
        for (int end=1; end<=n; end++) {
            for (int pos=Math.max(0,end-longest); pos<end; pos++) {
                Float score = scores.get(value.substring(pos,end));
                if (score!=null && best[pos]+score>best[end]) {
                    best[end]=best[pos]+score;
                    from[end]=pos;
                }
            }
        }
        if (Double.isInfinite(best[n])) return "";
        String result="";
        for (int i=n;i>0;i=from[i]) result=value.substring(from[i],i)+" "+result;
        return result.trim();
    }

    private static BufferedReader reader(File f) throws IOException {
        return new BufferedReader(new InputStreamReader(new FileInputStream(f), StandardCharsets.UTF_8));
    }

    static String keywordLine(String tokens,int id,float[] thresholds) {
        float threshold=thresholds[id];
        if (!(threshold>0 && threshold<=1)) throw new IllegalArgumentException("Invalid keyword threshold");
        return tokens+" #"+Float.toString(threshold)+" @p"+id+"\n";
    }

    public SpellKeywords(File dir,String[] phrases,float[] thresholds) throws IOException {
        if (phrases.length!=thresholds.length) throw new IllegalArgumentException("Missing keyword threshold");
        try (BufferedReader in=reader(new File(dir,"scores.txt"))) {
            String row;
            while ((row=in.readLine())!=null) {
                String[] pair=row.split(" ");
                scores.put(pair[0],Float.parseFloat(pair[1]));
                longest=Math.max(longest,pair[0].length());
            }
        }
        Map<String,Integer> ids=new LinkedHashMap<>();
        for (int i=0;i<phrases.length;i++) {
            String tokens=pieces(phrases[i]);
            if (!tokens.isEmpty() && !ids.containsKey(tokens)) ids.put(tokens,i);
        }
        // Optional alternative pronunciations only for phrases present in this catalogue.
        try (BufferedReader in=reader(new File(dir,"aliases.txt"))) {
            String line;
            while ((line=in.readLine())!=null) {
                if (line.isEmpty() || line.startsWith("#")) continue;
                String[] parts=line.split("\\|");
                int index=Arrays.asList(phrases).indexOf(parts[0]);
                if (index<0) continue;
                for(int j=1;j<parts.length;j++) {
                    String tokens=pieces(parts[j]);
                    if (!tokens.isEmpty() && !ids.containsKey(tokens)) ids.put(tokens,index);
                }
            }
        }
        if (ids.isEmpty()) throw new IOException("No supported keywords");
        File keywords=File.createTempFile("spell-", ".txt",dir);
        try {
            try (Writer out=new OutputStreamWriter(new FileOutputStream(keywords),StandardCharsets.UTF_8)) {
                for (Map.Entry<String,Integer> e:ids.entrySet())
                    out.write(keywordLine(e.getKey(),e.getValue(),thresholds));
            }
            OnlineTransducerModelConfig net=OnlineTransducerModelConfig.builder()
                .setEncoder(new File(dir,"encoder.onnx").getPath())
                .setDecoder(new File(dir,"decoder.onnx").getPath())
                .setJoiner(new File(dir,"joiner.onnx").getPath()).build();
            OnlineModelConfig model=OnlineModelConfig.builder().setTransducer(net)
                .setNumThreads(1).setDebug(false).setProvider("cpu").setTokens(new File(dir,"tokens.txt").getPath()).build();
            detector=new KeywordSpotter(KeywordSpotterConfig.builder()
                .setOnlineModelConfig(model).setKeywordsFile(keywords.getPath())
                .setMaxActivePaths(8).setKeywordsScore(2f).setKeywordsThreshold(.05f)
                .setNumTrailingBlanks(1).build());
            stream=detector.createStream();
            if (stream.getPtr()==0) throw new IOException("No stream");
        } catch (IOException|RuntimeException|LinkageError failure) {
            close();
            throw failure;
        } finally { keywords.delete(); }
    }

    public void nextSample() {
        stream.release();
        stream=detector.createStream();
    }

    public int accept(float[] audio) {
        stream.acceptWaveform(audio,16000);
        int hit=-1;
        while (detector.isReady(stream)) {
            detector.decode(stream);
            String key=detector.getResult(stream).getKeyword();
            if (key!=null && key.startsWith("p")) {
                hit=Integer.parseInt(key.substring(1));
                detector.reset(stream);
            }
        }
        return hit;
    }

    public void close() {
        if (stream!=null) { stream.release(); stream=null; }
        if (detector!=null) { detector.release(); detector=null; }
    }
}
