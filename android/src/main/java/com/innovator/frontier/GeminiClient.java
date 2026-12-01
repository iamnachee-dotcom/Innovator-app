package com.innovator.frontier;

import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Gemini REST client. HTTPS only, key in header, bounded request, no logging of credentials. */
public final class GeminiClient {
    public static final class Reply {
        public final String text;
        public final int inputTokens, outputTokens;
        Reply(String text,int inputTokens,int outputTokens){this.text=text;this.inputTokens=inputTokens;this.outputTokens=outputTokens;}
    }
    private GeminiClient(){}
    public static Reply chat(String key,String model,JSONArray history,String extraInstructions) throws Exception {
        if(!SafeInput.validModel(model))throw new IllegalArgumentException("Invalid model. Open Settings.");
        if(key==null||key.length()<10)throw new IllegalArgumentException("Add your Gemini key in Settings first.");
        JSONObject body=new JSONObject();JSONArray contents=new JSONArray();
        for(int i=0;i<history.length();i++){
            JSONObject msg=history.optJSONObject(i);if(msg==null)continue;
            String role=msg.optString("role","");
            if(!role.equals("user")&&!role.equals("model"))continue;
            String text=SafeInput.truncate(msg.optString("text"),6500);
            if(text.isEmpty())continue;
            contents.put(new JSONObject().put("role",role).put("parts",new JSONArray().put(new JSONObject().put("text",text))));
        }
        if(contents.length()==0)throw new IllegalArgumentException("Type a message first.");
        body.put("contents",contents);
        String rules="You are Innovator App, a helpful research and product-design assistant. Be accurate, disclose uncertainty, never invent source citations, and don't claim external actions were completed. Keep responses actionable and concise.";
        String skill=SafeInput.truncate(extraInstructions,1500);
        if(!skill.isEmpty()) rules += " Enabled user-selected instructions: "+skill;
        body.put("systemInstruction",new JSONObject().put("parts",new JSONArray().put(new JSONObject().put("text",rules))));
        body.put("generationConfig",new JSONObject().put("maxOutputTokens",450).put("temperature",0.6));
        JSONObject response=request("https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",key,"POST",body);
        JSONArray candidates=response.optJSONArray("candidates");
        if(candidates==null||candidates.length()==0)throw new IOException("Gemini did not return a reply. It may have been blocked by model safety rules.");
        JSONObject content=candidates.getJSONObject(0).optJSONObject("content");
        JSONArray parts=content==null?null:content.optJSONArray("parts");
        StringBuilder output=new StringBuilder();
        if(parts!=null)for(int i=0;i<parts.length();i++){JSONObject part=parts.optJSONObject(i);String chunk=part==null?"":part.optString("text","");if(!chunk.isEmpty())output.append(chunk);}
        if(output.length()==0)throw new IOException("Gemini returned an empty text response.");
        JSONObject usage=response.optJSONObject("usageMetadata");
        return new Reply(output.toString(),usage==null?0:usage.optInt("promptTokenCount"),usage==null?0:usage.optInt("candidatesTokenCount"));
    }
    public static List<String> models(String key) throws Exception {
        JSONObject json=request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=100",key,"GET",null);
        JSONArray list=json.optJSONArray("models");List<String> result=new ArrayList<>();
        if(list!=null)for(int i=0;i<list.length();i++){
            JSONObject o=list.optJSONObject(i);if(o==null)continue;
            JSONArray methods=o.optJSONArray("supportedGenerationMethods");boolean valid=false;
            if(methods!=null)for(int j=0;j<methods.length();j++)if("generateContent".equals(methods.optString(j)))valid=true;
            String name=o.optString("name","");if(name.startsWith("models/"))name=name.substring(7);
            if(valid&&SafeInput.validModel(name))result.add(name);
        }
        return result;
    }
    private static JSONObject request(String url,String key,String method,JSONObject body) throws Exception {
        HttpURLConnection conn=(HttpURLConnection)new URL(url).openConnection();
        conn.setConnectTimeout(15000);conn.setReadTimeout(45000);conn.setUseCaches(false);
        conn.setRequestMethod(method);conn.setRequestProperty("x-goog-api-key",key);
        conn.setRequestProperty("Accept","application/json");
        try{
            if(body!=null){
                conn.setDoOutput(true);conn.setRequestProperty("Content-Type","application/json; charset=utf-8");
                byte[] bytes=body.toString().getBytes(StandardCharsets.UTF_8);
                if(bytes.length>125000)throw new IOException("Request context too large. Clear older conversation messages.");
                try(OutputStream out=conn.getOutputStream()){out.write(bytes);}
            }
            int code=conn.getResponseCode();
            InputStream source=code>=400?conn.getErrorStream():conn.getInputStream();
            if(source==null)throw new IOException(SafeInput.friendlyError(code));
            byte[] bytes;
            try(InputStream in=source){bytes=in.readNBytes(1000000);}
            if(code<200||code>=300)throw new IOException(SafeInput.friendlyError(code));
            return new JSONObject(new String(bytes,StandardCharsets.UTF_8));
        }finally{conn.disconnect();}
    }
}
