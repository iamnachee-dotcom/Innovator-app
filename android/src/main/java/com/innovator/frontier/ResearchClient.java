package com.innovator.frontier;

import android.util.Xml;
import org.json.JSONArray;
import org.json.JSONObject;
import org.xmlpull.v1.XmlPullParser;
import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Bounded public research requests; results are leads, not independent verification. */
public final class ResearchClient {
    public static final class Result {
        public final String source,title,summary,url;
        public Result(String source,String title,String summary,String url){this.source=source;this.title=title;this.summary=summary;this.url=url;}
    }
    public static final class Search {
        public final List<Result> results;
        public final boolean cached;
        Search(List<Result> results,boolean cached){this.results=results;this.cached=cached;}
    }
    private static final class Cached {
        final List<Result> value;final long until;
        Cached(List<Result> value,long until){this.value=value;this.until=until;}
    }
    private final Map<String,Cached> cache=new HashMap<>();
    public synchronized Search search(String source,String topic)throws Exception {
        topic=SafeInput.truncate(topic,120);
        if(topic.isEmpty())throw new IllegalArgumentException("Enter a research topic first.");
        if(!source.equals("GitHub")&&!source.equals("arXiv"))throw new IllegalArgumentException("Unsupported source.");
        String key=source+"|"+topic.toLowerCase();
        Cached hit=cache.get(key);
        if(hit!=null&&System.currentTimeMillis()<hit.until)return new Search(hit.value,true);
        List<Result> result=source.equals("GitHub")?github(topic):arxiv(topic);
        cache.put(key,new Cached(result,System.currentTimeMillis()+15*60*1000L));
        return new Search(result,false);
    }
    private static List<Result> github(String topic)throws Exception {
        String q=URLEncoder.encode(topic,"UTF-8");
        String data=fetch("https://api.github.com/search/repositories?q="+q+"&per_page=5&sort=updated");
        JSONObject json=new JSONObject(data);JSONArray items=json.optJSONArray("items");List<Result> found=new ArrayList<>();
        if(items!=null)for(int i=0;i<Math.min(5,items.length());i++){
            JSONObject o=items.optJSONObject(i);if(o==null)continue;
            found.add(new Result("GitHub repository",o.optString("full_name"),o.optString("description","No description provided"),o.optString("html_url")));
        }
        return found;
    }
    private static List<Result> arxiv(String topic)throws Exception {
        String q=URLEncoder.encode("all:"+topic,"UTF-8");
        String data=fetch("https://export.arxiv.org/api/query?search_query="+q+"&start=0&max_results=5&sortBy=submittedDate&sortOrder=descending");
        XmlPullParser parser=Xml.newPullParser();parser.setInput(new StringReader(data));
        List<Result> found=new ArrayList<>();String title="",summary="",id="",field="";boolean inside=false;
        for(int event=parser.getEventType();event!=XmlPullParser.END_DOCUMENT;event=parser.next()){
            if(event==XmlPullParser.START_TAG){
                String name=parser.getName();if(name.equals("entry")){inside=true;title="";summary="";id="";}else if(inside&&(name.equals("title")||name.equals("summary")||name.equals("id")))field=name;
            }else if(event==XmlPullParser.TEXT&&inside){
                String text=parser.getText();
                if(field.equals("title"))title+=text;else if(field.equals("summary"))summary+=text;else if(field.equals("id"))id+=text;
            }else if(event==XmlPullParser.END_TAG){
                String name=parser.getName();if(name.equals("entry")){inside=false;found.add(new Result("arXiv preprint",title.trim(),SafeInput.truncate(summary.replaceAll("\\s+"," "),220),id.trim()));}
                if(name.equals(field))field="";
            }
        }
        return found;
    }
    private static String fetch(String uri)throws Exception {
        URL u=new URL(uri);
        if(!"https".equals(u.getProtocol())||!(u.getHost().equals("api.github.com")||u.getHost().equals("export.arxiv.org")))throw new SecurityException("Source URL not allowed");
        HttpURLConnection c=(HttpURLConnection)u.openConnection();
        c.setConnectTimeout(12000);c.setReadTimeout(18000);c.setInstanceFollowRedirects(false);
        c.setRequestProperty("User-Agent","Innovator-App-Mobile/0.1 (research client)");
        try{
            int status=c.getResponseCode();if(status>=300&&status<400)throw new IOException("Source redirected; request refused for safety.");
            if(status!=200)throw new IOException("Public research source returned HTTP "+status);
            try(InputStream in=c.getInputStream()){
                byte[] data=in.readNBytes(300001);if(data.length>300000)throw new IOException("Source response too large.");
                return new String(data,StandardCharsets.UTF_8);
            }
        }finally{c.disconnect();}
    }
}
