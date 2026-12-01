package com.innovator.frontier;

import android.content.Context;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.nio.charset.StandardCharsets;

/** Local-only conversation log. No cloud sync or analytics. */
public final class ChatStore {
    private final Context context;
    private JSONArray messages;
    public ChatStore(Context context){this.context=context.getApplicationContext();load();}
    private synchronized void load(){
        try(InputStream in=context.openFileInput("chat-history.json")){
            byte[] bytes=in.readAllBytes();messages=new JSONArray(new String(bytes,StandardCharsets.UTF_8));
        }catch(Exception e){messages=new JSONArray();}
    }
    public synchronized void append(String role,String message){
        try{messages.put(new JSONObject().put("role",role).put("text",SafeInput.truncate(message,12000)));}catch(Exception ignored){}
        if(messages.length()>120){JSONArray cut=new JSONArray();for(int i=messages.length()-120;i<messages.length();i++)cut.put(messages.optJSONObject(i));messages=cut;}
        save();
    }
    public synchronized JSONArray all(){try{return new JSONArray(messages.toString());}catch(Exception e){return new JSONArray();}}
    public synchronized JSONArray lastForGemini(int limit){
        JSONArray a=new JSONArray();int start=Math.max(0,messages.length()-limit);
        for(int i=start;i<messages.length();i++){
            JSONObject m=messages.optJSONObject(i);
            if(m==null)continue;
            String role=m.optString("role");
            if(role.equals("user")||role.equals("model"))a.put(m);
        }
        return a;
    }
    public synchronized void clear(){messages=new JSONArray();save();}
    private void save(){
        try(OutputStream out=context.openFileOutput("chat-history.json",Context.MODE_PRIVATE)){
            out.write(messages.toString().getBytes(StandardCharsets.UTF_8));
        }catch(IOException ignored){}
    }
}
