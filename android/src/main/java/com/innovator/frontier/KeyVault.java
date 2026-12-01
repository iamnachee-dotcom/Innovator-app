package com.innovator.frontier;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.security.SecureRandom;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** Encrypts a locally remembered Gemini key using AndroidKeyStore, never source control. */
public final class KeyVault {
    private static final String ALIAS = "innovator.gemini.aes.v1";
    private final SharedPreferences prefs;
    private volatile String sessionKey;
    public KeyVault(Context context) {
        prefs=context.getSharedPreferences("innovator_settings",Context.MODE_PRIVATE);
    }
    private SecretKey secret() throws Exception {
        KeyStore ks=KeyStore.getInstance("AndroidKeyStore"); ks.load(null);
        if(!ks.containsAlias(ALIAS)){
            KeyGenerator gen=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
            gen.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).build());
            gen.generateKey();
        }
        return (SecretKey)ks.getKey(ALIAS,null);
    }
    public void save(String key, boolean remember) throws Exception {
        key=key==null?"":key.trim();
        if(key.length()<10 || key.length()>512 || key.contains("\n"))throw new IllegalArgumentException("Enter a valid Gemini API key.");
        if(!remember){sessionKey=key;prefs.edit().remove("key_blob").apply();return;}
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,secret());
        byte[] ct=cipher.doFinal(key.getBytes(StandardCharsets.UTF_8));
        String blob=Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP)+":"+Base64.encodeToString(ct,Base64.NO_WRAP);
        prefs.edit().putString("key_blob",blob).apply();sessionKey=key;
    }
    public String get() throws Exception {
        if(sessionKey!=null && !sessionKey.isEmpty())return sessionKey;
        String blob=prefs.getString("key_blob","");
        if(blob.isEmpty())return "";
        String[] parts=blob.split(":",2);
        if(parts.length!=2)throw new IllegalStateException("Saved key is damaged. Clear and re-enter your key.");
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,secret(),new GCMParameterSpec(128,Base64.decode(parts[0],Base64.DEFAULT)));
        sessionKey=new String(cipher.doFinal(Base64.decode(parts[1],Base64.DEFAULT)),StandardCharsets.UTF_8);
        return sessionKey;
    }
    public boolean hasSavedKey(){return prefs.contains("key_blob");}
    public void clear(){sessionKey=null;prefs.edit().remove("key_blob").apply();}
    public String model(){return prefs.getString("model","gemini-2.5-flash");}
    public void setModel(String s){if(!SafeInput.validModel(s))throw new IllegalArgumentException("Use a model name such as gemini-2.5-flash.");prefs.edit().putString("model",s).apply();}
}
