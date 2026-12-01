package com.innovator.frontier;

import android.content.Context;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

/** Only data-only text instructions. No code, class loading, scripts or network permissions. */
public final class AddonStore {
    private final SharedPreferences prefs;
    private final JSONArray defaults;
    public AddonStore(Context context){
        prefs=context.getSharedPreferences("innovator_addons",Context.MODE_PRIVATE);
        JSONArray found;
        try(InputStream in=context.getAssets().open("addons.json")){
            found=new JSONArray(new String(in.readAllBytes(),StandardCharsets.UTF_8));
        }catch(Exception e){found=new JSONArray();}
        defaults=found;
    }
    public synchronized JSONArray all(){
        JSONArray all=new JSONArray();
        for(int i=0;i<defaults.length();i++)all.put(defaults.optJSONObject(i));
        JSONArray custom=getCustom();
        for(int i=0;i<custom.length();i++)all.put(custom.optJSONObject(i));
        return all;
    }
    public boolean enabled(JSONObject o){
        String id=o.optString("id");
        return prefs.getBoolean("enabled_"+id,o.optBoolean("enabled",false));
    }
    public void setEnabled(String id,boolean enabled){
        if(!SafeInput.validAddOnId(id))throw new IllegalArgumentException("Invalid add-on ID");
        prefs.edit().putBoolean("enabled_"+id,enabled).apply();
    }
    public synchronized String instructions(){
        JSONArray all=all();StringBuilder rules=new StringBuilder();
        for(int i=0;i<all.length();i++){
            JSONObject o=all.optJSONObject(i);
            if(o!=null&&enabled(o)){
                String rule=o.optString("instruction","").trim();
                if(rule.length()<=550&&rules.length()+rule.length()+2<=1500)rules.append(rule).append("\n");
            }
        }
        return rules.toString();
    }
    public synchronized void importText(String raw)throws Exception {
        if(raw==null||raw.length()>2500)throw new IllegalArgumentException("Add-on JSON must be smaller than 2,500 characters.");
        JSONObject obj=new JSONObject(raw);
        String id=obj.optString("id"),name=obj.optString("name"),description=obj.optString("description"),instruction=obj.optString("instruction");
        if(!SafeInput.validAddOnId(id)||name.isBlank()||name.length()>60||description.length()>180||instruction.isBlank()||instruction.length()>550)
            throw new IllegalArgumentException("Invalid add-on. Provide id, name, description, instruction within size limits.");
        if(instruction.indexOf('\u0000')>=0)throw new IllegalArgumentException("Invalid instruction text.");
        JSONArray all=all();
        for(int i=0;i<all.length();i++)if(id.equals(all.optJSONObject(i).optString("id")))
            throw new IllegalArgumentException("An add-on with that ID already exists.");
        JSONArray custom=getCustom();
        if(custom.length()>=15)throw new IllegalArgumentException("Maximum 15 custom add-ons.");
        custom.put(new JSONObject().put("id",id).put("name",name).put("description",description)
            .put("instruction",instruction).put("enabled",false));
        prefs.edit().putString("custom",custom.toString()).apply();
    }
    private JSONArray getCustom(){
        try{return new JSONArray(prefs.getString("custom","[]"));}catch(Exception e){return new JSONArray();}
    }
}
