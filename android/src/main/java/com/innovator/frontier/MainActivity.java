package com.innovator.frontier;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.webkit.WebView;
import android.widget.*;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Native, single-user Android client; never exposes the Python server or runs generated code. */
public final class MainActivity extends Activity {
    private static final int BG=Color.rgb(12,24,40), PANEL=Color.rgb(24,40,59), EDGE=Color.rgb(53,78,96);
    private static final int WHITE=Color.rgb(235,244,248), MUTED=Color.rgb(157,178,192), TEAL=Color.rgb(83,225,183), BLUE=Color.rgb(38,83,100);
    private static final int REQ_IMPORT=201, REQ_EXPORT=202;
    private LinearLayout root, page;
    private FrameLayout frame;
    private ScrollView chatScroll;
    private LinearLayout chatMessages;
    private Button chatSend;
    private TextView chatStatus;
    private String selected="Chat",chatDraft="",researchQuery="",researchSource="GitHub", ideaTitle="",ideaFields="Name, Description, Status";
    private boolean busy=false;
    private KeyVault vault;private ChatStore chat;private AddonStore addons;private ResearchClient research;
    private final ExecutorService io=Executors.newSingleThreadExecutor();
    private String pendingHtml="",pendingExportName="";

    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().setStatusBarColor(BG);getWindow().setNavigationBarColor(BG);
        getWindow().setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        vault=new KeyVault(this);chat=new ChatStore(this);addons=new AddonStore(this);research=new ResearchClient();
        if(state!=null){selected=state.getString("tab","Chat");chatDraft=state.getString("draft","");}
        else if(!vault.hasSavedKey())selected="Settings";
        draw();
    }
    @Override protected void onSaveInstanceState(Bundle out){super.onSaveInstanceState(out);out.putString("tab",selected);out.putString("draft",chatDraft);}
    @Override protected void onDestroy(){io.shutdownNow();super.onDestroy();}
    private int dp(float n){return (int)(n*getResources().getDisplayMetrics().density+0.5f);}
    private GradientDrawable background(int color,int stroke,int radius){
        GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(dp(radius));if(stroke!=0)g.setStroke(dp(1),stroke);return g;
    }
    private LinearLayout vertical(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    private LinearLayout horizontal(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    private TextView text(String s,int size,int color,boolean heavy){
        TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);
        t.setLineSpacing(dp(2),1.05f);if(heavy)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;
    }
    private void pad(View v,int a,int b,int c,int d){v.setPadding(dp(a),dp(b),dp(c),dp(d));}
    private Button button(String title,boolean primary){
        Button b=new Button(this);b.setText(title);b.setAllCaps(false);b.setTextSize(14);
        b.setTextColor(primary?BG:WHITE);b.setBackground(background(primary?TEAL:BLUE,0,12));
        b.setMinHeight(dp(46));pad(b,16,8,16,8);return b;
    }
    private EditText input(String hint,String value,int lines){
        EditText e=new EditText(this);e.setTextColor(WHITE);e.setHintTextColor(MUTED);e.setHint(hint);e.setTextSize(15);e.setSingleLine(lines<=1);
        if(lines>1){e.setMinLines(lines);e.setMaxLines(5);e.setGravity(Gravity.TOP);}
        e.setText(value);pad(e,12,11,12,11);e.setBackground(background(PANEL,EDGE,12));
        return e;
    }
    private LinearLayout card(){LinearLayout l=vertical();pad(l,16,15,16,15);l.setBackground(background(PANEL,EDGE,16));return l;}
    private void addGap(LinearLayout target,int h){Space s=new Space(this);target.addView(s,new LinearLayout.LayoutParams(1,dp(h)));}
    private void heading(LinearLayout l,String title,String detail){l.addView(text(title,22,WHITE,true));addGap(l,5);l.addView(text(detail,13,MUTED,false));addGap(l,20);}
    private void switchTo(String name){selected=name;draw();}
    private void draw(){
        root=vertical();root.setBackgroundColor(BG);setContentView(root);
        LinearLayout header=vertical();pad(header,18,15,18,12);root.addView(header);
        header.addView(text("✦  INNOVATOR APP",20,TEAL,true));
        header.addView(text("Imagine  •  Research  •  Build",12,MUTED,false));
        HorizontalScrollView tabs=new HorizontalScrollView(this);tabs.setHorizontalScrollBarEnabled(false);root.addView(tabs);
        LinearLayout tabrow=horizontal();pad(tabrow,12,4,12,8);tabs.addView(tabrow);
        for(String tab:new String[]{"Chat","Research","Build","Add-ons","Settings"}){
            Button b=button(tab,tab.equals(selected));b.setTextSize(13);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-2,dp(42));p.setMargins(dp(3),0,dp(3),0);tabrow.addView(b,p);b.setOnClickListener(v->switchTo(tab));
        }
        frame=new FrameLayout(this);root.addView(frame,new LinearLayout.LayoutParams(-1,0,1));
        switch(selected){case "Chat":showChat();break;case "Research":showResearch();break;case "Build":showBuild();break;case "Add-ons":showAddOns();break;default:showSettings();}
    }
    private LinearLayout scrollPage(){
        ScrollView scroll=new ScrollView(this);scroll.setFillViewport(false);frame.addView(scroll,new FrameLayout.LayoutParams(-1,-1));
        page=vertical();pad(page,18,18,18,30);scroll.addView(page);return page;
    }
    private void toast(String message){Toast.makeText(this,message,Toast.LENGTH_LONG).show();}
    private void async(ThrowingJob task,ResultCallback cb){
        io.execute(()->{try{Object result=task.run();runOnUiThread(()->{if(!isFinishing())cb.complete(result,null);});}
            catch(Exception e){runOnUiThread(()->{if(!isFinishing())cb.complete(null,e.getMessage()==null?"Operation failed.":e.getMessage());});}});
    }
    private interface ThrowingJob { Object run()throws Exception; }
    private interface ResultCallback {void complete(Object result,String error);}

    private void showChat(){
        LinearLayout shell=vertical();pad(shell,16,8,16,16);frame.addView(shell,new FrameLayout.LayoutParams(-1,-1));
        LinearLayout label=horizontal();TextView info=text("Gemini Chat",18,WHITE,true);label.addView(info,new LinearLayout.LayoutParams(0,-2,1));
        Button erase=button("Clear",false);label.addView(erase);erase.setOnClickListener(v->new AlertDialog.Builder(this)
            .setTitle("Delete this chat?").setMessage("This removes saved messages from this device.")
            .setNegativeButton("Cancel",null).setPositiveButton("Delete",(d,w)->{chat.clear();switchTo("Chat");}).show());
        shell.addView(label);addGap(shell,10);
        chatScroll=new ScrollView(this);chatScroll.setFillViewport(true);shell.addView(chatScroll,new LinearLayout.LayoutParams(-1,0,1));
        chatMessages=vertical();chatScroll.addView(chatMessages);renderMessages();
        chatStatus=text(busy?"Waiting for Gemini…":"Uses your API key only when you tap Send.",12,MUTED,false);
        pad(chatStatus,4,8,4,8);shell.addView(chatStatus);
        EditText box=input("Ask Innovator anything…",chatDraft,3);shell.addView(box,new LinearLayout.LayoutParams(-1,-2));
        addGap(shell,8);
        chatSend=button("Send to Gemini",true);chatSend.setEnabled(!busy);shell.addView(chatSend);
        chatSend.setOnClickListener(v->{
            String prompt=SafeInput.truncate(box.getText().toString(),6000);
            if(prompt.isEmpty()){toast("Type a message first.");return;}
            final String key;
            try{key=vault.get();if(key.isEmpty()){switchTo("Settings");toast("Add your Gemini API key first.");return;}}
            catch(Exception e){switchTo("Settings");toast("Couldn't unlock saved key. Enter it again.");return;}
            chatDraft="";box.setText("");chat.append("user",prompt);renderMessages();chatSend.setEnabled(false);busy=true;
            chatStatus.setText("Waiting for Gemini…");
            JSONArray context=chat.lastForGemini(14);
            String model=vault.model(),rules=addons.instructions();
            async(()->GeminiClient.chat(key,model,context,rules),(result,error)->{
                busy=false;chatSend.setEnabled(true);
                if(error!=null){chatStatus.setText(error);return;}
                GeminiClient.Reply answer=(GeminiClient.Reply)result;chat.append("model",answer.text);renderMessages();
                chatStatus.setText(answer.inputTokens>0?"Tokens: "+answer.inputTokens+" in · "+answer.outputTokens+" out":"Gemini replied. Token count not supplied.");
            });
        });
    }
    private void renderMessages(){
        if(chatMessages==null)return;chatMessages.removeAllViews();JSONArray all=chat.all();
        if(all.length()==0){
            LinearLayout welcome=card();welcome.addView(text("Welcome to Innovator",19,TEAL,true));addGap(welcome,8);
            welcome.addView(text("Set your API key in Settings, then ask a question. Your chat history stays on this tablet. Enable skills in Add-ons to guide responses.",15,WHITE,false));
            chatMessages.addView(welcome);return;
        }
        for(int i=0;i<all.length();i++){
            JSONObject item=all.optJSONObject(i);if(item==null)continue;
            boolean user=item.optString("role").equals("user");
            LinearLayout bubble=vertical();bubble.setBackground(background(user?BLUE:PANEL,user?0:EDGE,14));pad(bubble,14,12,14,12);
            bubble.addView(text(user?"YOU":"INNOVATOR",11,user?TEAL:MUTED,true));addGap(bubble,5);
            bubble.addView(text(item.optString("text"),15,WHITE,false));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(user?dp(26):0,dp(6),user?0:dp(16),dp(7));chatMessages.addView(bubble,p);
        }
        chatScroll.post(()->chatScroll.fullScroll(View.FOCUS_DOWN));
    }

    private void showSettings(){
        LinearLayout l=scrollPage();heading(l,"Connect Gemini","Your key is entered here, never in source code or GitHub.");
        LinearLayout privacy=card();privacy.addView(text("Private on this device",16,TEAL,true));addGap(privacy,5);
        privacy.addView(text("A remembered key is encrypted with Android Keystore. Session-only keys aren't saved. Messages are stored locally and are sent to Google only when you tap Send.",13,WHITE,false));l.addView(privacy);addGap(l,16);
        l.addView(text("Gemini API key",13,MUTED,true));addGap(l,6);
        EditText key=input("Paste API key (hidden)","",1);key.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        l.addView(key);addGap(l,6);
        l.addView(text(vault.hasSavedKey()?"A saved encrypted key is available. Leave this blank to keep it.":"No remembered key yet. You can start with a free-tier key if your Google project is eligible.",12,MUTED,false));addGap(l,12);
        Switch remember=new Switch(this);remember.setText("Remember encrypted key on this tablet");remember.setTextColor(WHITE);remember.setChecked(true);l.addView(remember);addGap(l,12);
        l.addView(text("Model name",13,MUTED,true));addGap(l,6);
        EditText model=input("gemini-2.5-flash",vault.model(),1);l.addView(model);addGap(l,10);
        Button save=button("Save settings & open chat",true);l.addView(save);addGap(l,10);
        save.setOnClickListener(v->{
            try{String m=model.getText().toString().trim();vault.setModel(m);
                if(!key.getText().toString().trim().isEmpty())vault.save(key.getText().toString(),remember.isChecked());
                if(vault.get().isEmpty())throw new IllegalArgumentException("Enter a Gemini API key first.");
                key.setText("");switchTo("Chat");toast("Configuration saved on this tablet.");
            }catch(Exception e){new AlertDialog.Builder(this).setMessage(e.getMessage()).setPositiveButton("OK",null).show();}
        });
        Button pick=button("Load available models (1 request)",false);l.addView(pick);addGap(l,10);
        pick.setOnClickListener(v->{
            try{String k=key.getText().toString().trim();if(k.isEmpty())k=vault.get();if(k.isEmpty()){toast("Enter an API key first.");return;}
                pick.setEnabled(false);final String api=k;
                async(()->GeminiClient.models(api),(result,error)->{
                    pick.setEnabled(true);
                    if(error!=null){toast(error);return;}
                    @SuppressWarnings("unchecked") List<String> found=(List<String>)result;
                    if(found.isEmpty()){toast("No supported generateContent models were returned.");return;}
                    new AlertDialog.Builder(this).setTitle("Select Gemini model").setItems(found.toArray(new String[0]),(d,w)->model.setText(found.get(w))).setNegativeButton("Cancel",null).show();
                });
            }catch(Exception e){toast("Could not read saved key. Re-enter it.");}
        });
        Button test=button("Test Gemini connection (1 request)",false);l.addView(test);addGap(l,10);
        test.setOnClickListener(v->{
            try{String k=key.getText().toString().trim();if(k.isEmpty())k=vault.get();if(k.isEmpty()){toast("Enter your API key first.");return;}
                String m=model.getText().toString().trim();test.setEnabled(false);final String api=k;
                JSONArray history=new JSONArray().put(new JSONObject().put("role","user").put("text","Reply with one short greeting."));
                async(()->GeminiClient.chat(api,m,history,""),(result,error)->{
                    test.setEnabled(true);new AlertDialog.Builder(this).setTitle(error==null?"Connection successful":"Connection failed")
                    .setMessage(error==null?"Gemini responded successfully. Your key and model worked for this request.":error).setPositiveButton("OK",null).show();
                });
            }catch(Exception e){toast("Enter or unlock a valid key.");}
        });
        Button remove=button("Remove saved API key",false);l.addView(remove);
        remove.setOnClickListener(v->new AlertDialog.Builder(this).setTitle("Remove key?").setMessage("Removes the stored API key from this device.")
            .setNegativeButton("Cancel",null).setPositiveButton("Remove",(d,w)->{vault.clear();switchTo("Settings");}).show());
        addGap(l,22);l.addView(text("Security reminder",16,WHITE,true));addGap(l,5);
        l.addView(text("Do not paste the key in chat, screenshots, public add-ons, or GitHub. A modified or rooted device may compromise local secrets. You control which requests are sent.",13,MUTED,false));
    }

    private void showResearch(){
        LinearLayout l=scrollPage();heading(l,"Discover technology","Browse public GitHub repositories or arXiv preprints. Results are research leads, not independently verified claims.");
        EditText query=input("Search: robotics, energy storage, accessibility…",researchQuery,2);l.addView(query);addGap(l,10);
        RadioGroup source=new RadioGroup(this);source.setOrientation(RadioGroup.HORIZONTAL);
        for(String label:new String[]{"GitHub","arXiv"}){
            RadioButton radio=new RadioButton(this);radio.setText(label);radio.setTextColor(WHITE);radio.setId(View.generateViewId());radio.setChecked(label.equals(researchSource));source.addView(radio);
            radio.setOnClickListener(v->{researchSource=label;});
        }
        l.addView(source);addGap(l,10);
        Button search=button("Search public sources",true);l.addView(search);addGap(l,10);
        TextView status=text("Searches are opt-in and use a 15-minute local cache.",12,MUTED,false);l.addView(status);addGap(l,16);
        LinearLayout results=vertical();l.addView(results);
        search.setOnClickListener(v->{
            researchQuery=query.getText().toString().trim();if(researchQuery.isEmpty()){toast("Enter a topic first.");return;}
            search.setEnabled(false);status.setText("Searching "+researchSource+"…");results.removeAllViews();
            String target=researchSource,term=researchQuery;
            async(()->research.search(target,term),(value,error)->{
                search.setEnabled(true);
                if(error!=null){status.setText(error);return;}
                ResearchClient.Search s=(ResearchClient.Search)value;
                status.setText(s.results.size()+" results · "+(s.cached?"reused cached response":"public network request"));
                if(s.results.isEmpty())results.addView(text("No results for this query. Try another term.",14,MUTED,false));
                for(ResearchClient.Result r:s.results){
                    LinearLayout card=card();card.addView(text(r.title,16,WHITE,true));addGap(card,7);
                    card.addView(text(r.source,11,TEAL,true));addGap(card,5);
                    card.addView(text(SafeInput.truncate(r.summary,260),13,MUTED,false));addGap(card,11);
                    LinearLayout buttons=horizontal();Button open=button("Open source",false);buttons.addView(open,new LinearLayout.LayoutParams(0,dp(46),1));
                    Button use=button("Use as idea",true);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,dp(46),1);p.setMargins(dp(8),0,0,0);buttons.addView(use,p);
                    card.addView(buttons);LinearLayout.LayoutParams cp=new LinearLayout.LayoutParams(-1,-2);cp.setMargins(0,0,0,dp(12));results.addView(card,cp);
                    open.setOnClickListener(w->{
                        if(r.url.startsWith("https://github.com/")||r.url.startsWith("https://arxiv.org/"))startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(r.url)));
                        else toast("Source link is not on an approved domain.");
                    });
                    use.setOnClickListener(w->{ideaTitle=SafeInput.truncate(r.title,70);switchTo("Build");toast("Research lead copied into prototype builder. Review it before building.");});
                }
            });
        });
    }

    private void showBuild(){
        LinearLayout l=scrollPage();heading(l,"Prototype Builder","Create a real offline HTML records app from a few fields. No Gemini key, Docker, or model tokens needed.");
        LinearLayout expl=card();expl.addView(text("What you get",16,TEAL,true));addGap(expl,5);
        expl.addView(text("A standalone HTML file that you can open in Chrome, use offline, store records, search, delete, and export as JSON. This is a prototype—not an APK or general-purpose code agent.",13,WHITE,false));l.addView(expl);addGap(l,18);
        l.addView(text("Prototype name",13,MUTED,true));addGap(l,6);
        EditText name=input("Example: Idea Tracker",ideaTitle,1);l.addView(name);addGap(l,15);
        l.addView(text("Fields (comma separated)",13,MUTED,true));addGap(l,6);
        EditText fields=input("Name, Description, Status",ideaFields,2);l.addView(fields);addGap(l,15);
        Button preview=button("Preview offline app",true);l.addView(preview);addGap(l,9);
        Button export=button("Save HTML prototype to tablet",false);l.addView(export);addGap(l,13);
        TextView status=text("Your approved prototype is generated locally. No external execution.",12,MUTED,false);l.addView(status);
        preview.setOnClickListener(v->{
            try{ideaTitle=name.getText().toString();ideaFields=fields.getText().toString();String html=HtmlPrototype.generate(ideaTitle,ideaFields);showPreview(html);}
            catch(Exception e){status.setText(e.getMessage());}
        });
        export.setOnClickListener(v->{
            try{ideaTitle=name.getText().toString();ideaFields=fields.getText().toString();pendingHtml=HtmlPrototype.generate(ideaTitle,ideaFields);
                pendingExportName=SafeInput.truncate(ideaTitle.replaceAll("[^a-zA-Z0-9._-]","-"),45)+".html";
                Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT);intent.addCategory(Intent.CATEGORY_OPENABLE);intent.setType("text/html");intent.putExtra(Intent.EXTRA_TITLE,pendingExportName);
                startActivityForResult(intent,REQ_EXPORT);
            }catch(Exception e){status.setText(e.getMessage());}
        });
        addGap(l,22);
        l.addView(text("Advanced invention workflow",16,WHITE,true));addGap(l,7);
        l.addView(text("The full Frontier Forge Python/Docker coding lab remains in the desktop repository. It cannot run safely as part of this Android APK. This mobile builder is intentionally constrained to an offline HTML prototype.",13,MUTED,false));
        Button github=button("View complete project on GitHub",false);l.addView(github);
        github.setOnClickListener(v->openExternal("https://github.com/iamnachee-dotcom/Innovator-app"));
    }
    private void showPreview(String html){
        frame.removeAllViews();LinearLayout wrap=vertical();frame.addView(wrap,new FrameLayout.LayoutParams(-1,-1));
        Button back=button("← Back to builder",false);wrap.addView(back,new LinearLayout.LayoutParams(-1,dp(48)));back.setOnClickListener(v->switchTo("Build"));
        WebView browser=new WebView(this);browser.getSettings().setJavaScriptEnabled(true);
        browser.getSettings().setAllowFileAccess(false);browser.getSettings().setAllowContentAccess(false);
        browser.getSettings().setBlockNetworkLoads(true);browser.getSettings().setDomStorageEnabled(true);
        browser.loadDataWithBaseURL("https://offline.innovator.invalid/",html,"text/html","UTF-8",null);
        wrap.addView(browser,new LinearLayout.LayoutParams(-1,0,1));
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(result!=RESULT_OK||data==null||data.getData()==null)return;
        if(request==REQ_EXPORT){
            try(OutputStream stream=getContentResolver().openOutputStream(data.getData())){
                if(stream==null)throw new IllegalStateException("Couldn't open selected save location.");
                stream.write(pendingHtml.getBytes(StandardCharsets.UTF_8));toast("Saved HTML prototype to your tablet.");
            }catch(Exception e){toast("Couldn't save HTML: "+e.getMessage());}
            pendingHtml="";
        }else if(request==REQ_IMPORT){
            try(InputStream in=getContentResolver().openInputStream(data.getData())){
                if(in==null)throw new IllegalStateException("Cannot read add-on file.");
                byte[] raw=in.readNBytes(2501);addons.importText(new String(raw,StandardCharsets.UTF_8));
                toast("Add-on imported disabled. Review it before enabling.");switchTo("Add-ons");
            }catch(Exception e){toast("Import refused: "+e.getMessage());}
        }
    }
    private void showAddOns(){
        LinearLayout l=scrollPage();heading(l,"Skills & Add-ons","Turn skills on or off. Their instructions are added only to future Gemini prompts.");
        LinearLayout notice=card();notice.addView(text("Safe expansion",16,TEAL,true));addGap(notice,6);
        notice.addView(text("Add-ons are plain text instructions only. They cannot execute code, access files, send requests, or silently install upgrades. Imported instructions are untrusted: read them before switching them on.",13,WHITE,false));l.addView(notice);addGap(l,15);
        JSONArray entries=addons.all();
        for(int i=0;i<entries.length();i++){
            JSONObject entry=entries.optJSONObject(i);if(entry==null)continue;
            LinearLayout box=card();LinearLayout line=horizontal();
            LinearLayout copy=vertical();copy.addView(text(entry.optString("name"),16,WHITE,true));addGap(copy,4);
            copy.addView(text(entry.optString("description"),12,MUTED,false));
            line.addView(copy,new LinearLayout.LayoutParams(0,-2,1));
            Switch toggle=new Switch(this);toggle.setChecked(addons.enabled(entry));line.addView(toggle);
            box.addView(line);addGap(box,9);
            Button show=button("Read instructions",false);box.addView(show);
            show.setOnClickListener(v->new AlertDialog.Builder(this).setTitle(entry.optString("name"))
                .setMessage(entry.optString("instruction")).setPositiveButton("Close",null).show());
            toggle.setOnCheckedChangeListener((compound,checked)->addons.setEnabled(entry.optString("id"),checked));
            LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,0,0,dp(10));l.addView(box,p);
        }
        Button importFile=button("Import instruction add-on (.json)",true);l.addView(importFile);
        importFile.setOnClickListener(v->{Intent in=new Intent(Intent.ACTION_OPEN_DOCUMENT);in.addCategory(Intent.CATEGORY_OPENABLE);in.setType("*/*");startActivityForResult(in,REQ_IMPORT);});
        addGap(l,12);l.addView(text("Add-on format: JSON fields id, name, description, instruction. Maximum 15 custom instruction packs; all imported packs start disabled.",12,MUTED,false));
        addGap(l,17);Button upgrades=button("Check for new APK builds",false);l.addView(upgrades);
        upgrades.setOnClickListener(v->openExternal("https://github.com/iamnachee-dotcom/Innovator-app/actions/workflows/android-apk.yml"));
    }
    private void openExternal(String url){startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}
}
