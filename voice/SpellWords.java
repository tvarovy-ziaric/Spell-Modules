package site.arnavigator.spell;

import java.io.*;
import java.util.*;

// A separate recognizer for visual feedback. It never sees the casting decoder's stream.
public final class SpellWords implements AutoCloseable {
    private static final float THRESHOLD = .10f;
    private static final String[][] ALTERNATIVES = {
        {"ignis","igniece","in this","in his","it is","in these","it needs"},
        {"orbis","obvious","on this","obes","or miss"},
        {"magnus","magnals","magnost","maddens","nagnos","snackles"},
        {"fulgur","full go","forgo","foogle","fuller"},
        {"arcus","arkus","across","accos","a cost"},
        {"volta","walka","multa","walter","voter"},
        {"defendo","defender"}
    };
    private final String[] names;
    private final SpellKeywords words;

    public SpellWords(File model, String[] tokens) throws IOException {
        Map<String,String> vocabulary = new LinkedHashMap<>();
        for (String token : tokens)
            if (!token.isEmpty()) vocabulary.put(token, token);
        for (String[] row : ALTERNATIVES) {
            if (!vocabulary.containsKey(row[0])) continue;
            for (int i=1; i<row.length; i++)
                if (!vocabulary.containsKey(row[i])) vocabulary.put(row[i], row[0]);
        }
        names = vocabulary.values().toArray(new String[0]);
        float[] thresholds = new float[names.length];
        Arrays.fill(thresholds, THRESHOLD);
        words = new SpellKeywords(model, vocabulary.keySet().toArray(new String[0]), thresholds);
    }

    public String accept(float[] audio) {
        int match = words.accept(audio);
        return match < 0 ? null : names[match];
    }

    public void nextSample() { words.nextSample(); }
    @Override public void close() { words.close(); }
}
