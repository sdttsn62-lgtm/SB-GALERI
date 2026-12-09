#!/usr/bin/env python3
"""Apply reviewed source corrections to the original 12.0 archive. Fail closed on drift."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root=Path(sys.argv[1])
src=root/"app/src/main/java/com/mihenk/galeri"
res=root/"app/src/main/res"
def replace(path,old,new,expected=1):
    s=path.read_text(encoding="utf-8")
    if s.count(old)!=expected:
        raise SystemExit(f"Unexpected {path.name}: {old[:100]!r} ({s.count(old)} != {expected})")
    path.write_text(s.replace(old,new),encoding="utf-8")

m=src/"MainActivity.java"
v=src/"PhotoViewer.java"
r=src/"RetouchTools.java"
# Avoid magic numeric IDs; use Android-generated IDs and stable child indices.
replace(m,"r.setId(100+i)","r.setId(View.generateViewId())")
replace(m,"themes.check(100+themeId)","themes.check(themes.getChildAt(Math.max(0,Math.min(names.length-1,themeId))).getId())")
replace(m,"r.setId(200+i)","r.setId(View.generateViewId())")
replace(m,"cols.check(200+columns)","cols.check(cols.getChildAt(Math.max(0,Math.min(3,columns-2))).getId())")
replace(m,"themes.getCheckedRadioButtonId()-100","themes.indexOfChild(themes.findViewById(themes.getCheckedRadioButtonId()))")
replace(m,"cols.getCheckedRadioButtonId()-200","2+cols.indexOfChild(cols.findViewById(cols.getCheckedRadioButtonId()))")
# Use AppCompat widget in explicitly compatible dialog context; preserve platform activity themes.
replace(v,"final class ZoomImage extends ImageView","final class ZoomImage extends androidx.appcompat.widget.AppCompatImageView")
replace(v,"ZoomImage(){super(a);","ZoomImage(){super(new android.view.ContextThemeWrapper(a,a.themeId>=2?androidx.appcompat.R.style.Theme_AppCompat_Light:androidx.appcompat.R.style.Theme_AppCompat));")
replace(v,"@Override public boolean onSingleTapConfirmed(MotionEvent e){performClick();return true;}","@Override public boolean onSingleTapConfirmed(MotionEvent e){return true;}")
replace(v,"if(action==MotionEvent.ACTION_UP&&!multi&&scale<=1.01f){","if(action==MotionEvent.ACTION_UP&&!multi&&Math.abs(e.getX()-downX)<a.dp(8)&&Math.abs(e.getY()-downY)<a.dp(8))performClick();if(action==MotionEvent.ACTION_UP&&!multi&&scale<=1.01f){")
replace(m,"image=new ImageView(MainActivity.this);image.setScaleType(ImageView.ScaleType.FIT_CENTER);","image=new androidx.appcompat.widget.AppCompatImageView(new android.view.ContextThemeWrapper(MainActivity.this,themeId>=2?androidx.appcompat.R.style.Theme_AppCompat_Light:androidx.appcompat.R.style.Theme_AppCompat)){@Override public boolean performClick(){super.performClick();return true;}};image.setContentDescription(\"İncelenen fotoğraf. Çöp adayı ve Koru düğmeleriyle de karar verebilirsiniz.\");image.setScaleType(ImageView.ScaleType.FIT_CENTER);")
replace(r,"public boolean onTouchEvent(android.view.MotionEvent e){if(e.getAction()!=MotionEvent.ACTION_DOWN)return true;","@Override public boolean performClick(){super.performClick();return true;}\n   @Override public boolean onTouchEvent(android.view.MotionEvent e){if(e.getAction()!=MotionEvent.ACTION_UP)return true;")
replace(r,"return true;int x=Math.min(w-1","return true;performClick();int x=Math.min(w-1")
# The previous CI patch is now part of this versioned source fix.
replace(r,'previous=pixels;pixels=out;dirty=true;draw();hint.setText("Rötuş uygulandı.','previous=pixels;pixels=out;dirty=true;Session.this.draw();hint.setText("Rötuş uygulandı.')
# Use maintained AndroidX Exif implementation explicitly rather than platform variant.
for p in src.glob("*.java"):
    s=p.read_text(encoding="utf-8")
    if "android.media.ExifInterface" in s:
        p.write_text(s.replace("android.media.ExifInterface","androidx.exifinterface.media.ExifInterface"),encoding="utf-8")
replace(root/"app/build.gradle","dependencies {","dependencies {\n implementation 'androidx.exifinterface:exifinterface:1.4.2'\n implementation 'androidx.appcompat:appcompat:1.8.0'\n implementation 'com.google.mlkit:face-detection:16.1.7'\n implementation 'com.google.mlkit:image-labeling:17.0.9'\n implementation 'org.tensorflow:tensorflow-lite:2.17.0'\n implementation 'com.microsoft.onnxruntime:onnxruntime-android:1.20.0'")
replace(root/"app/build.gradle","versionCode 12; versionName '12.0.0'","versionCode 57; versionName '12.4.28'")
# Explicitly prevent device transfers and cloud backup of private vault/key metadata.
replace(root/"app/src/main/AndroidManifest.xml",'android:allowBackup="false"','android:allowBackup="false" android:fullBackupContent="false" android:dataExtractionRules="@xml/sb_data_extraction_rules"')
(res/"xml").mkdir(exist_ok=True)
rules=ET.Element("data-extraction-rules")
for section in ("cloud-backup","device-transfer"):
    node=ET.SubElement(rules,section)
    for domain in ("root","file","database","sharedpref","external","device_root","device_file","device_database","device_sharedpref"):
        ET.SubElement(node,"exclude",domain=domain,path=".")
ET.ElementTree(rules).write(res/"xml/sb_data_extraction_rules.xml",encoding="utf-8",xml_declaration=True)
# Move flagged Turkish UI strings into Android resources, not lint suppressions.
strings=ET.Element("resources")
def resource(key,value):
    ET.SubElement(strings,"string",name=key).text=value
def fmt(p,old,key,value,args="",ctx="a"):
    resource(key,value)
    expr=(ctx+"." if ctx else "")+"getString(R.string."+key+(", "+args if args else "")+")"
    replace(p,"setText("+old+")","setText("+expr+")")
def plain(p,old,key,ctx="a",expected=1):
    resource(key,old)
    replace(p,'setText("'+old+'")',"setText(R.string."+key+")",expected)
e=src/"ExtraTools.java"
l=src/"LocationAlbums.java"
fmt(e,'name+"  "+(p-initial)',"slider_value","%1$s  %2$d","name, p-initial")
fmt(e,'"Video taraması: "+n+" / "+list.size()',"video_scan_progress","Video taraması: %1$d / %2$d","n, list.size()")
fmt(l,'"Konum taraması: "+current+" / "+photos.size()',"location_scan_progress","Konum taraması: %1$d / %2$d","current, photos.size()")
plain(m,"Fotoğraf erişimi kaldırıldı. Menüden yeniden izin verebilirsin.","access_removed")
replace(m,'r.setText(""+i)','r.setText(String.format(java.util.Locale.getDefault(),"%d",i))')
plain(m,"Sade fotoğraf görünümü (dosya adlarını gizle)","compact_gallery")
fmt(m,'"İçerik taraması: "+done+" / "+work.size()+" • "+errors+" hata"',"content_scan_progress","İçerik taraması: %1$d / %2$d • Hata: %3$d","done, work.size(), errors","")
fmt(m,'shown.size()+" fotoğraf"+(group.isEmpty()?"":" • grup")+(album.isEmpty()?"":" • albüm")+(period.isEmpty()?"":" • "+period)+(filter==14&&category>=0?" • "+CategoryEngine.NAMES[category]:"")',"gallery_count","Fotoğraf: %1$d%2$s%3$s%4$s%5$s",'shown.size(), group.isEmpty()?"":getString(R.string.group_suffix), album.isEmpty()?"":getString(R.string.album_suffix), period.isEmpty()?"":getString(R.string.bullet_suffix,period), filter==14&&category>=0?getString(R.string.bullet_suffix,CategoryEngine.NAMES[category]):""',"")
resource("group_suffix","\" • grup\"")
resource("album_suffix","\" • albüm\"")
resource("bullet_suffix","\" • %1$s\"")
resource("limited_suffix","\"  ·  Sınırlı izin\"")
fmt(m,'all.size()+" fotoğraf  ·  "+size(bytes)+(partial()?"  ·  Sınırlı izin":"")',"gallery_summary","Fotoğraf: %1$d  ·  %2$s%3$s",'all.size(), size(bytes), partial()?getString(R.string.limited_suffix):""',"")
fmt(m,'"İncelenen "+done+" / "+snapshot.size()+" · "+reused+" hazır analiz"',"scan_progress","İncelenen: %1$d / %2$d · Hazır analiz: %3$d","done, snapshot.size(), reused","")
fmt(m,'"JPEG kopyaları: "+done+" / "+eligible.size()',"jpeg_progress","JPEG kopyaları: %1$d / %2$d","done, eligible.size()","")
fmt(m,'marked.size()+" çöp adayı"',"review_marked","Çöp adayı: %1$d","marked.size()","")
fmt(m,'"Fotoğraf "+(at+1)+" / "+list.size()',"review_heading","Fotoğraf %1$d / %2$d","at+1, list.size()","")
fmt(m,'marked.size()+" aday • "+size(bytes)+" • sola aday / sağa koru"',"review_stats","Aday: %1$d • %2$s • sola aday / sağa koru","marked.size(), size(bytes)","")
resource("protected_suffix","\" • ★ Korunan\"")
fmt(m,'p.name+"\n"+DateEngine.format(p.date.millis)+" • "+p.date.source+"\n"+p.w+" × "+p.h+" • "+size(p.size)+(p.favorite?" • ★ Korunan":"")'.replace("\n","\\n"),"review_info",r"%1$s\n%2$s • %3$s\n%4$d × %5$d • %6$s%7$s",'p.name, DateEngine.format(p.date.millis), p.date.source, p.w, p.h, size(p.size), p.favorite?getString(R.string.protected_suffix):""',"")
plain(m,"İnceleme tamamlandı","review_done")
plain(m,"Bitir ile onay ekranına geçin veya geri alın.","review_finish_hint")
fmt(m,'(selected.contains(p.key)?"✓ ":"")+(p.favorite?"★ ":"")+p.name',"gallery_item_label","%1$s%2$s%3$s",'selected.contains(p.key)?getString(R.string.selected_prefix):"", p.favorite?getString(R.string.favorite_prefix):"", p.name',"")
resource("selected_prefix","\"✓ \"")
resource("favorite_prefix","\"★ \"")
fmt(v,'(index+1)+" / "+list.size()+"  ·  "+p.name',"viewer_heading","%1$d / %2$d  ·  %3$s","index+1, list.size(), p.name")
fmt(v,'DateEngine.format(p.date.millis)+" · "+p.date.source+"\\n"+p.w+" × "+p.h+" · "+a.size(p.size)+" · Açılıyor…"',"viewer_loading",r"%1$s · %2$s\n%3$d × %4$d · %5$s · Açılıyor…","DateEngine.format(p.date.millis), p.date.source, p.w, p.h, a.size(p.size)")
resource("viewer_failed","\" · Görüntü açılamadı\"")
resource("viewer_zoom","\" · Çift dokun / yakınlaştır\"")
fmt(v,'DateEngine.format(p.date.millis)+" · "+p.date.source+"\\n"+p.w+" × "+p.h+" · "+a.size(p.size)+(result==null?" · Görüntü açılamadı":" · Çift dokun / yakınlaştır")',"viewer_details",r"%1$s · %2$s\n%3$d × %4$d · %5$s%6$s","DateEngine.format(p.date.millis), p.date.source, p.w, p.h, a.size(p.size), a.getString(result==null?R.string.viewer_failed:R.string.viewer_zoom)")
fmt(v,'DateEngine.format(p.date.millis)+" · "+full.getWidth()+" × "+full.getHeight()+" · Tam çözünürlük"',"viewer_full","%1$s · %2$d × %3$d · Tam çözünürlük","DateEngine.format(p.date.millis), full.getWidth(), full.getHeight()")
plain(v,"HD","viewer_hd",expected=2)
plain(v,"Tam","viewer_original")
for key,value in [
 ("retouch_source","Temiz bir bölgeye dokun."),
 ("retouch_working","İyileştirme uygulanıyor…"),
 ("retouch_done","İşlem uygulandı. Önce / sonra ile karşılaştır."),
 ("retouch_failed","İyileştirme yapılamadı."),
 ("retouch_source_selected","Kaynak seçildi. Şimdi lekeye dokun."),
 ("retouch_applied","Rötuş uygulandı. Yeni kaynak seçebilir veya geri alabilirsin."),
 ("retouch_apply_failed","Rötuş yapılamadı.")]:
    plain(r,value,key)
ET.indent(strings)
ET.ElementTree(strings).write(res/"values/sb_strings.xml",encoding="utf-8",xml_declaration=True)
props=root/"gradle.properties"
with props.open("a",encoding="utf-8") as f:
    f.write("\nandroid.useAndroidX=true\n")
print("Reviewed SB GALERI fixes applied; no lint suppressions.")

# Handle swipe directly in a named accessible view, rather than an external listener.
replace(m,'image=new androidx.appcompat.widget.AppCompatImageView(new android.view.ContextThemeWrapper(MainActivity.this,themeId>=2?androidx.appcompat.R.style.Theme_AppCompat_Light:androidx.appcompat.R.style.Theme_AppCompat)){@Override public boolean performClick(){super.performClick();return true;}};','image=new ReviewImage();')
replace(m,'image.setOnTouchListener((v,e)->{if(e.getAction()==MotionEvent.ACTION_DOWN){touchX=e.getX();touchY=e.getY();return true;}if(e.getAction()==MotionEvent.ACTION_UP){float dx=e.getX()-touchX,dy=e.getY()-touchY;if(Math.abs(dx)>dp(75)&&Math.abs(dx)>Math.abs(dy)*1.5f)decide(dx<0);else v.performClick();return true;}return true;});','')
replace(m,' Review(ArrayList<Photo> photos){list=photos;}', ''' final class ReviewImage extends androidx.appcompat.widget.AppCompatImageView {
  ReviewImage(){super(new android.view.ContextThemeWrapper(MainActivity.this,themeId>=2?androidx.appcompat.R.style.Theme_AppCompat_Light:androidx.appcompat.R.style.Theme_AppCompat));setClickable(true);}
  @Override public boolean performClick(){super.performClick();return true;}
  @Override public boolean onTouchEvent(MotionEvent e){
   switch(e.getActionMasked()){
    case MotionEvent.ACTION_DOWN: touchX=e.getX();touchY=e.getY();return true;
    case MotionEvent.ACTION_UP: float dx=e.getX()-touchX,dy=e.getY()-touchY;
     if(Math.abs(dx)>dp(75)&&Math.abs(dx)>Math.abs(dy)*1.5f)decide(dx<0);else performClick();return true;
    case MotionEvent.ACTION_CANCEL:return true;
    default:return true;
   }
  }
 }
 Review(ArrayList<Photo> photos){list=photos;}''')

# 12.0.3: opt-in automatic, read-only date indexing and clearer date conflicts.
date=src/"DateEngine.java"
# Zero is the missing-date sentinel, not a valid 1970 capture date.
replace(date,"static boolean valid(long m){return m>=","static boolean valid(long m){return m!=0 && m>=")
replace(date," public static String period(long m,boolean month)",''' public static boolean needsReview(long manual,long original,long filename,long taken,Result resolved){
  if(manual>0&&valid(manual))return false;
  if(resolved==null||resolved.confidence<3)return true;
  return valid(original)&&((valid(filename)&&Math.abs(original-filename)>2*86400000L)||(valid(taken)&&Math.abs(original-taken)>2*86400000L));
 }
 public static String period(long m,boolean month)''')
replace(m,"boolean favorite,systemFavorite,trashed;DateEngine.Result date;","boolean favorite,systemFavorite,trashed,dateIndexed;DateEngine.Result date;")
replace(m," boolean badDate(Photo p){return p.date.confidence<3||(p.manual==0&&p.original>0&&p.filedate>0&&Math.abs(p.original-p.filedate)>2*86400000L);}"," boolean badDate(Photo p){return DateEngine.needsReview(p.manual,p.original,p.filedate,p.taken,p.date);}")
replace(m,'tile("Tarihleri incele","EXIF, dosya adı ve medya bilgisi",dates?"Hazır":"Tara",()->startScan(false));','''tile("Tarihleri incele","EXIF, dosya adı ve medya bilgisi",dates?"Hazır":"Tara",()->startScan(false));tile("Otomatik tarih kontrolü","Arşiv açılırken yeni fotoğrafların EXIF tarihlerini oku",prefs.getBoolean("auto_exif",false)?"Açık":"Kapalı",this::autoDateSettings);''')
replace(m," void startScan(boolean visual){",''' void autoDateSettings(){
  if(busy)return;
  boolean enabled=prefs.getBoolean("auto_exif",false);
  new AlertDialog.Builder(this).setTitle("Otomatik tarih kontrolü")
   .setMessage("Açıldığında arşivi yüklerken yeni veya değişen fotoğrafların EXIF çekim tarihi okunur. İlk tarama uzun sürebilir. Fotoğrafların içeriği veya dosya tarihleri değişmez; yalnızca SB Galeri sıralaması ve yerel analiz kaydı güncellenir.")
   .setNegativeButton("Vazgeç",null)
   .setPositiveButton(enabled?"Kapat":"Etkinleştir",(d,n)->{
     prefs.edit().putBoolean("auto_exif",!enabled).apply();refresh();
     if(!enabled&&!busy&&hasPermission()&&!permissionRefreshPending&&!all.isEmpty()&&!loadedTrash&&!dates)startScan(false);
   }).show();
 }
 void startScan(boolean visual){''')
replace(m,"if(recorded!=null){p.original=recorded[0];p.digitized=recorded[1];}","if(recorded!=null){p.dateIndexed=true;p.original=recorded[0];p.digitized=recorded[1];}")
replace(m,"loadedTrash=trash;scanned=false;dates=false;finish(","loadedTrash=trash;scanned=false;dates=!all.isEmpty()&&all.stream().allMatch(p->p.dateIndexed);finish(")
replace(m,"if(showFilterDialog&&!busy&&hasPermission()&&!trash&&filter==14)contentAlbums();","if(showFilterDialog&&!busy&&hasPermission()&&!trash&&filter==14)contentAlbums();if(active&&!busy&&!permissionRefreshPending&&result.isEmpty()&&!trash&&filter==0&&hasPermission()&&!all.isEmpty()&&!dates&&prefs.getBoolean(\"auto_exif\",false))startScan(false);")
replace(m,"if(rec.dateDone){p.original=rec.original;p.digitized=rec.digitized;}","if(rec.dateDone){p.dateIndexed=true;p.original=rec.original;p.digitized=rec.digitized;}")
replace(m,"dates=!stopped;if(visual)","dates=!stopped&&all.stream().allMatch(p->p.dateIndexed);if(visual)")
replace(m,'for(Photo p:all){p.sig=null;p.exact="";p.similar="";p.suggestedDate=0;p.exactKeep=false;p.similarKeep=false;}finish(msg);','for(Photo p:all){p.dateIndexed=false;p.sig=null;p.exact="";p.similar="";p.suggestedDate=0;p.exactKeep=false;p.similarKeep=false;}finish(msg);')
test=root/"tests/CoreTest.java"
replace(test,'  check(DateEngine.period(d,false).equals("2017"),"yıl grubu");','''  check(!DateEngine.valid(0),"missing date is not Unix epoch");
  check(DateEngine.valid(-86400000L),"real pre-1970 dates remain valid");
  check(DateEngine.needsReview(0,d,now,now,DateEngine.resolve(0,d,now,0,now,now,now)),"EXIF and transfer dates conflict");
  check(DateEngine.needsReview(0,d,0,now,DateEngine.resolve(0,d,0,0,now,now,now)),"EXIF and media dates conflict");
  check(!DateEngine.needsReview(d,now,now,now,DateEngine.resolve(d,now,now,0,now,now,now)),"manual correction overrides conflicts");
  check(!DateEngine.needsReview(0,d,d,d,DateEngine.resolve(0,d,d,0,d,now,now)),"normal later file modification not conflict");
  check(!DateEngine.needsReview(0,d,0,0,DateEngine.resolve(0,d,0,0,0,now,now)),"missing hints not conflict");
  check(DateEngine.needsReview(0,0,d,d,DateEngine.resolve(0,0,d,0,d,now,now)),"filename dates remain estimates");
  check(DateEngine.period(d,false).equals("2017"),"yıl grubu");''')

# 12.1: compact visual language and explicit, persistent selection mode.
replace(src/"Palette.java","0xff101419,0xff1c252d,0xfff0f5f8,0xffa9bbc6,0xff80dfd3,0xffffca91,0xff102a2c,0xff303d45,0xff315c60","0xff0f1115,0xff171a20,0xfff3f4f6,0xffa7afbc,0xffc6a669,0xffffb4a9,0xff17130b,0xff30343b,0xff4a3d27")
(res/"drawable/ic_launcher.xml").write_text("""<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
<path android:fillColor="#0F1115" android:pathData="M0,0h108v108h-108z"/>
<path android:fillColor="#171A20" android:strokeColor="#C6A669" android:strokeWidth="1.4" android:pathData="M16,30Q16,16 30,16H78Q92,16 92,30V78Q92,92 78,92H30Q16,92 16,78Z"/>
<path android:fillColor="#C6A669" android:pathData="M31,33H53V39H36Q32,39 32,44Q32,48 37,49L46,51Q55,53 55,63Q55,75 42,75H26V69H42Q49,69 49,63Q49,58 43,57L34,55Q26,53 26,44Q26,33 31,33ZM59,33H70Q82,33 82,44Q82,51 76,53Q84,56 84,64Q84,75 71,75H59ZM65,39V50H70Q76,50 76,44Q76,39 70,39ZM65,56V69H71Q78,69 78,63Q78,56 71,56Z"/>
</vector>""",encoding="utf-8")
replace(m,"boolean compact=true, hubOpen=false;","boolean compact=true, hubOpen=false, selectionMode=false;")
replace(m,'LinearLayout head=horizontal();LinearLayout labels=vertical();TextView eyebrow=text("S B   G A L E R İ",10,ACC);eyebrow.setLetterSpacing(.14f);eyebrow.setTypeface(null,Typeface.BOLD);labels.addView(eyebrow);title=text("Fotoğraflar",30,INK);','LinearLayout head=horizontal();head.setGravity(Gravity.CENTER_VERTICAL);ImageView logo=new ImageView(this);logo.setImageResource(R.drawable.ic_launcher);logo.setContentDescription("SB");add(head,logo,dp(40),dp(40));LinearLayout labels=vertical();title=text("Fotoğraflar",20,INK);')
replace(m,'root.setPadding(dp(14),dp(8),dp(14),dp(4))','root.setPadding(dp(8),dp(4),dp(8),dp(4))')
replace(m,'add(gridBar,button("Seç",false,this::selectionMenu),-2,-2);','add(gridBar,button("Seç",false,()->{if(busy)return;selectionMode=true;updateAction();adapter.notifyDataSetChanged();}),-2,-2);')
replace(m,'if(!selected.isEmpty())toggle(shown.get(pos));else detail(shown.get(pos));','if(selectionMode||!selected.isEmpty())toggle(shown.get(pos));else detail(shown.get(pos));')
replace(m,'tab=n;selected.clear();','tab=n;selectionMode=false;selected.clear();')
replace(m,'category=-1;selected.clear();renderChips();','category=-1;selectionMode=false;selected.clear();renderChips();')
replace(m,'if(!selected.isEmpty()){selected.clear();refresh();return;}','if(selectionMode||!selected.isEmpty()){selectionMode=false;selected.clear();selectionChanged();return;}')
replace(m,'if(!selected.add(p.key))selected.remove(p.key);','selectionMode=true;if(!selected.add(p.key))selected.remove(p.key);')
replace(m,'selected.clear();for(Photo p:shown){if((p.favorite&&!p.trashed)','selectionMode=n!=3;selected.clear();for(Photo p:shown){if((p.favorite&&!p.trashed)')
start=m.read_text(encoding="utf-8")
a=start.index(" void updateAction(){")
b=start.index(" void trash(",a)
old=start[a:b]
replace(m,old,''' void pickVisible(boolean invert){
  if(busy)return;selectionMode=true;
  for(Photo p:shown){
   if(p.favorite&&!p.trashed){selected.remove(p.key);continue;}
   if(invert&&selected.contains(p.key))selected.remove(p.key);else selected.add(p.key);
  }
  selectionChanged();
 }
 TextView selectionCount,selectionPrimary; boolean selectionTrash; final java.util.HashMap<String,Photo> selectionIndex=new java.util.HashMap<>(); final java.util.HashMap<String,Integer> selectionPosition=new java.util.HashMap<>();
 void selectionChanged(){
  for(int i=0;i<grid.getChildCount();i++){View child=grid.getChildAt(i);if(child instanceof Cell)((Cell)child).updateSelection();}
  updateAction();
 }
 void updateAction(){
  if(action==null)return;
  boolean choosing=!hubOpen&&!busy&&(selectionMode||!selected.isEmpty());
  navigation.setVisibility(choosing?View.GONE:View.VISIBLE);
  gridBar.setVisibility(!hubOpen&&!choosing?View.VISIBLE:View.GONE);
  search.setVisibility(!hubOpen&&!choosing?View.VISIBLE:View.GONE);
  chipScroll.setVisibility(!hubOpen&&!choosing?View.VISIBLE:View.GONE);
  if(!choosing){action.setVisibility(View.GONE);action.removeAllViews();selectionCount=null;selectionPrimary=null;return;}
  boolean inTrash=filter==10;
  if(selectionCount!=null&&selectionPrimary!=null&&selectionTrash==inTrash){updateSelectionCount();return;}
  action.removeAllViews();selectionTrash=inTrash;
  action.setVisibility(View.VISIBLE);action.setOrientation(LinearLayout.VERTICAL);
  LinearLayout top=horizontal();top.setGravity(Gravity.CENTER_VERTICAL);
  TextView close=button("×",false,()->{selectionMode=false;selected.clear();selectionChanged();});close.setContentDescription("Seçimi kapat");add(top,close,dp(44),dp(48));
  selectionCount=text("",14,INK);top.addView(selectionCount,new LinearLayout.LayoutParams(0,-2,1));
  TextView selectAll=button("Tümünü seç",false,()->pickVisible(false));selectAll.setContentDescription("Görünen fotoğrafların tümünü seç");add(top,selectAll,-2,dp(48));
  TextView more=button("•••",false,this::selectionMenu);more.setContentDescription("Seçim seçenekleri");add(top,more,dp(44),dp(48));action.addView(top);
  LinearLayout bottom=horizontal();
  if(filter==10){TextView restore=button("Geri al",true,()->trash(selection(),false));selectionPrimary=restore;weight(bottom,restore);}
  else {
   TextView other=button("Diğer",false,()->{if(!selected.isEmpty())new AlertDialog.Builder(this).setItems(new String[]{"Seçimi tersine çevir","Tarih","Diğer araçlar"},(d,i)->{if(i==0)pickVisible(true);else if(i==1)dateActions(selection());else extra.batch(selection());}).show();else pickVisible(true);});weight(bottom,other);
   TextView del=button("Çöpe taşı",true,()->trash(selection(),true));selectionPrimary=del;weight(bottom,del);
  }
  action.addView(bottom);updateSelectionCount();
 }
 void updateSelectionCount(){
  long bytes=0;int n=0;boolean actionable=false;
  if(!selected.isEmpty())for(String key:selected){Photo p=selectionIndex.get(key);if(p!=null){n++;bytes+=p.size;if(selectionTrash?p.trashed:!p.trashed&&!p.favorite)actionable=true;}}
  selectionCount.setText(getString(R.string.sb_selection_count,n,size(bytes)));selectionPrimary.setEnabled(actionable);selectionPrimary.setAlpha(actionable?1f:.4f);
 }
''')
replace(m,'if(req==TRASH||req==RESTORE){selected.clear();','if(req==TRASH||req==RESTORE){selectionMode=false;selected.clear();')
replace(m,'void syncAccess(){if(isDestroyed()||isFinishing())return;','void syncAccess(){if(isDestroyed()||isFinishing())return;selectionMode=false;')
replace(m,'loading("Arşiv okunuyor…");selected.clear();','loading("Arşiv okunuyor…");selectionMode=false;selected.clear();')
replace(m,'mark.setText(selected.contains(p.key)?"✓":p.favorite?"★":"");mark.setVisibility(selected.contains(p.key)||p.favorite?View.VISIBLE:View.GONE);','mark.setText(selected.contains(p.key)?"✓":p.favorite?"★":selectionMode?"○":"");mark.setBackground(bg(selected.contains(p.key)||p.favorite?ACC:BG,14));mark.setTextColor(selected.contains(p.key)||p.favorite?ON_ACC:INK);mark.setVisibility(selectionMode||selected.contains(p.key)||p.favorite?View.VISIBLE:View.GONE);')
replace(m,'setBackground(bg(selected.contains(p.key)?SELECT:PANEL,10));','setBackground(bg(selected.contains(p.key)?SELECT:BG,10));')
replace(m,'TextView d=text(desc,13,MUTED);add(hub,d,-1,-2);','')
replace(m,'TextView b=text(subtitle,12,MUTED);b.setPadding(0,dp(5),0,0);l.addView(b);','')
replace(m,'box.setPadding(dp(14),dp(12),dp(14),dp(12));','box.setPadding(dp(14),dp(15),dp(14),dp(15));box.setGravity(Gravity.CENTER_VERTICAL);')
replace(m,'void openTab(int n){','void animateContent(){View target=hubOpen?hubScroll:grid;if(target==null)return;target.animate().cancel();target.setAlpha(.72f);target.setTranslationY(dp(5));target.animate().alpha(1f).translationY(0).setDuration(150).start();}\n void openTab(int n){')
replace(m,'if(loadedTrash){load(false);}else refresh();}','if(loadedTrash){load(false);}else {refresh();if(hubOpen){hubScroll.scrollTo(0,0);hubScroll.post(()->hubScroll.scrollTo(0,0));}else grid.setSelection(0);animateContent();}}')
replace(m,'void browse(int f){if(busy)return;hubOpen=false;search.setText("");switchFilter(f);}','void browse(int f){if(busy)return;hubOpen=false;search.setText("");switchFilter(f);animateContent();}')
replace(v,'a.weight(controls,a.button("Araçlar",true,this::tools));','a.weight(controls,a.button("Araçlar",false,this::tools));a.weight(controls,a.button("Çöp",true,()->{MainActivity.Photo p=current();if(p.favorite&&!p.trashed){a.toast("Favori korunuyor.");return;}dialog.dismiss();a.trash(new ArrayList<>(Collections.singletonList(p)),!p.trashed);}));')
replace(v,'if(result!=null)image.install(result);','if(result!=null){image.install(result);image.animate().cancel();image.setAlpha(.65f);image.animate().alpha(1f).setDuration(120).start();}')
replace(m,'if(t==token&&dialog.isShowing())image.setImageBitmap(b);','if(t==token&&dialog.isShowing()){image.setImageBitmap(b);image.animate().cancel();image.setAlpha(.65f);image.animate().alpha(1f).setDuration(120).start();}')
# Resource-backed selection count; preserve all safety messages and system prompts.
resource("sb_selection_count","%1$d seçili · %2$s")
ET.indent(strings)
ET.ElementTree(strings).write(res/"values/sb_strings.xml",encoding="utf-8",xml_declaration=True)

# 12.2: visual albums, restrained icon navigation, range selection, immersive viewer.
# Native vector icons are original geometric marks, not copied vendor branding.
for name,path in {
 "library":"M3,3H10V10H3ZM14,3H21V10H14ZM3,14H10V21H3ZM14,14H21V21H14Z",
 "albums":"M3,6H8L10,8H21V20H3ZM3,6V4H9L11,6H21V8",
 "clean":"M12,2L14.5,9.5L22,12L14.5,14.5L12,22L9.5,14.5L2,12L9.5,9.5Z",
 "time":"M12,3A9,9 0,1 1,11.99 3M12,6V12L16,14"
}.items():
    (res/"drawable"/("sb_nav_"+name+".xml")).write_text(f'''<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24"><path android:fillColor="#00000000" android:strokeColor="#FFFFFFFF" android:strokeWidth="1.65" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="{path}"/></vector>''',encoding="utf-8")
replace(m,'String[] icons={"▦","▣","✧","◷"};','int[] icons={R.drawable.sb_nav_library,R.drawable.sb_nav_albums,R.drawable.sb_nav_clean,R.drawable.sb_nav_time};')
replace(m,'TextView icon=text(icons[i],23,tab==i?ACC:MUTED);icon.setGravity(Gravity.CENTER);item.addView(icon);','ImageView icon=new ImageView(this);icon.setImageResource(icons[i]);icon.setColorFilter(tab==i?ACC:MUTED);item.addView(icon,new LinearLayout.LayoutParams(dp(23),dp(23)));')
replace(m,'item.setBackground(bg(tab==i?PANEL:BG,14));','item.setBackground(bg(tab==i?SELECT:BG,16));item.setSelected(tab==i);')
replace(m,'grid=new GridView(this);','grid=new SelectGrid();')
replace(m,'grid.setHorizontalSpacing(dp(3));grid.setVerticalSpacing(dp(3));','grid.setHorizontalSpacing(dp(2));grid.setVerticalSpacing(dp(2));')
replace(m,'setPadding(dp(3),dp(3),dp(3),dp(4));im=new ImageView','setPadding(dp(1),dp(1),dp(1),dp(1));im=new ImageView')
replace(m,'dp(28+3*(columns-1)))/columns-dp(6)','dp(16+2*(columns-1)))/columns-dp(2)')
replace(m,'im.setBackground(bg(PANEL,9));','im.setBackground(bg(PANEL,4));')
replace(m,'im.setBackground(bg(LINE,9));','im.setBackground(bg(LINE,4));')
replace(m,'for(int i:new int[]{0,8,9,11,14,4,5,1,2,3,12,6,7,13,15,10})','for(int i:new int[]{0,8,4,5,11,14})')
replace(m,'search.setHint("Ara · fotoğraf, yıl, belge, yazı");','search.setHint("Ara");')
replace(m,'String[] names={"Gece · grafit ve turkuaz","Orman · koyu yeşil ve adaçayı","Porselen · açık ve petrol mavisi","Kum · sıcak bej ve bakır"};','String[] names={"Gece · şampanya","Orman · koyu yeşil ve adaçayı","Porselen · açık ve petrol mavisi","Kum · sıcak bej ve bakır"};')
replace(m,'section("Koleksiyonlar","Klasörler ve akıllı albümler");','section("Koleksiyonlar","");albumCovers();')
replace(m,' void drawHub(){', ''' void albumCovers(){
  LinkedHashMap<String,Photo> covers=new LinkedHashMap<>();HashMap<String,Integer> totals=new HashMap<>();
  for(Photo p:all){if(p.trashed)continue;totals.merge(p.path,1,Integer::sum);Photo old=covers.get(p.path);if(old==null||p.date.millis>old.date.millis)covers.put(p.path,p);}
  ArrayList<Photo> sorted=new ArrayList<>(covers.values());sorted.sort(Comparator.comparingLong((Photo p)->p.date.millis).reversed());
  LinearLayout row=null;
  for(int i=0;i<Math.min(6,sorted.size());i++){
   Photo p=sorted.get(i);if(i%2==0){row=horizontal();hub.addView(row);}
   LinearLayout card=vertical();card.setPadding(dp(3),dp(3),dp(3),dp(6));ImageView cover=new ImageView(this);cover.setScaleType(ImageView.ScaleType.CENTER_CROP);cover.setBackground(bg(PANEL,12));cover.setClipToOutline(true);card.addView(cover,new LinearLayout.LayoutParams(-1,dp(112)));
   TextView name=text(albumName(p),14,INK);name.setMaxLines(1);name.setEllipsize(android.text.TextUtils.TruncateAt.END);add(card,name,-1,-2);add(card,text(String.valueOf(totals.get(p.path)),11,MUTED),-1,-2);
   card.setContentDescription(albumName(p)+" · "+totals.get(p.path));card.setOnClickListener(view->{if(busy)return;selectionMode=false;selected.clear();hubOpen=false;filter=9;album=p.path;group="";period="";category=-1;search.setText("");renderChips();refresh();grid.setSelection(0);animateContent();});
   weight(row,card);
   if(i%2==0&&i==Math.min(6,sorted.size())-1)weight(row,new View(this));
   if(hasPermission())thumbs.submit(()->{try{Bitmap b=getContentResolver().loadThumbnail(p.uri,new Size(320,240),null);runOnUiThread(()->{if(!isDestroyed()&&hasPermission()&&cover.isAttachedToWindow())cover.setImageBitmap(b);else b.recycle();});}catch(Exception ignored){}});
  }
 }
 void drawHub(){''')
replace(m,' void toggle(Photo p){',''' final class SelectGrid extends GridView{
  float sx,sy;int anchor=-1,last=-1;boolean dragging,adding;
  SelectGrid(){super(MainActivity.this);}
  void extend(int pos){
   if(pos<0||pos>=shown.size()||last==pos)return;
   int from=Math.min(last,pos),to=Math.max(last,pos);
   for(int i=Math.max(0,from);i<=to;i++){
    Photo p=shown.get(i);if(p.favorite&&!p.trashed)continue;
    if(adding)selected.add(p.key);else selected.remove(p.key);
   }
   last=pos;selectionChanged();
  }
  @Override public boolean dispatchTouchEvent(MotionEvent e){
   int type=e.getActionMasked();
   if(type==MotionEvent.ACTION_DOWN){sx=e.getX();sy=e.getY();anchor=pointToPosition((int)sx,(int)sy);dragging=false;last=-1;}
   if(type==MotionEvent.ACTION_MOVE&&selectionMode&&!busy&&e.getPointerCount()==1&&anchor>=0&&anchor<shown.size()){
    float dx=Math.abs(e.getX()-sx),dy=Math.abs(e.getY()-sy);
    if(!dragging&&dx>dp(12)&&dx>dy*1.4f){
     dragging=true;adding=!selected.contains(shown.get(anchor).key);last=anchor;
     MotionEvent cancelEvent=MotionEvent.obtain(e);cancelEvent.setAction(MotionEvent.ACTION_CANCEL);super.dispatchTouchEvent(cancelEvent);cancelEvent.recycle();
     Photo p=shown.get(anchor);if(!p.favorite||p.trashed){if(adding)selected.add(p.key);else selected.remove(p.key);}
     selectionChanged();
    }
    if(dragging){extend(pointToPosition((int)e.getX(),(int)e.getY()));return true;}
   }
   if(dragging){if(type==MotionEvent.ACTION_UP||type==MotionEvent.ACTION_CANCEL||type==MotionEvent.ACTION_POINTER_DOWN){dragging=false;anchor=-1;}return true;}
   return super.dispatchTouchEvent(e);
  }
 }
 void toggle(Photo p){''')
# Preserve the non-destructive standard system confirmation. The gestures never delete files.
replace(v,'TextView heading,details,star,prev,next,quality;','TextView heading,details,star,prev,next,quality;LinearLayout chromeTop,chromeNav,chromeActions;boolean immersive;')
replace(v,'LinearLayout top=a.horizontal();','LinearLayout top=a.horizontal();chromeTop=top;')
replace(v,'LinearLayout nav=a.horizontal();','LinearLayout nav=a.horizontal();chromeNav=nav;')
replace(v,'LinearLayout controls=a.horizontal();','LinearLayout controls=a.horizontal();chromeActions=controls;')
replace(v,'image.setContentDescription("Fotoğraf; çift dokunarak veya iki parmakla yakınlaştır");','image.setContentDescription("Fotoğraf; dokunarak araçları gizle, yana kaydırarak değiştir");image.setOnClickListener(view->toggleChrome());')
replace(v,' void release(){',''' void toggleChrome(){
  immersive=!immersive;int visibility=immersive?View.GONE:View.VISIBLE;
  chromeTop.setVisibility(visibility);chromeNav.setVisibility(visibility);chromeActions.setVisibility(visibility);details.setVisibility(visibility);
 }
 void release(){''')
replace(v,'@Override public boolean onSingleTapConfirmed(MotionEvent e){return true;}','@Override public boolean onSingleTapConfirmed(MotionEvent e){performClick();return true;}')
replace(v,'if(action==MotionEvent.ACTION_UP&&!multi&&Math.abs(e.getX()-downX)<a.dp(8)&&Math.abs(e.getY()-downY)<a.dp(8))performClick();','')
replace(v,'if(Math.abs(dx)>a.dp(72)&&Math.abs(dx)>Math.abs(dy)*1.5f)move(dx<0?1:-1);','if(Math.abs(dx)>a.dp(72)&&Math.abs(dx)>Math.abs(dy)*1.5f)move(dx<0?1:-1);else if(dy>a.dp(120)&&dy>Math.abs(dx)*1.5f)dialog.dismiss();')
replace(v,'heading.setText(a.getString(R.string.viewer_heading, index+1, list.size(), p.name))','heading.setText(DateEngine.format(p.date.millis))')
# Keep precise filename and EXIF information available from the existing info action.

# 12.2.1: selection must stay within the displayed set; avoid bitmap rebinds while dragging.
replace(m,'selectionMode=true;updateAction();adapter.notifyDataSetChanged();','selectionMode=true;selectionChanged();')
replace(m,'if(!selected.add(p.key))selected.remove(p.key);adapter.notifyDataSetChanged();updateAction();','if(!selected.add(p.key))selected.remove(p.key);selectionChanged();')
replace(m,'ArrayList<Photo> selection(){ArrayList<Photo> list=new ArrayList<>();for(Photo p:all)','ArrayList<Photo> selection(){ArrayList<Photo> list=new ArrayList<>();for(Photo p:shown)')
replace(m,'shown.sort(cmp);adapter.notifyDataSetChanged();','shown.sort(cmp);selectionIndex.clear();selectionPosition.clear();for(int i=0;i<shown.size();i++){Photo p=shown.get(i);selectionIndex.put(p.key,p);selectionPosition.put(p.key,i);}if(!selected.isEmpty())selected.retainAll(selectionIndex.keySet());adapter.notifyDataSetChanged();')
replace(m,'ImageView im;TextView label,sub,mark;Cell(){','ImageView im;TextView label,sub,mark;Photo boundPhoto;Cell(){')
replace(m,'void bind(Photo p){if(thumbJob','void updateSelection(){Photo p=boundPhoto;if(p==null)return;setBackground(bg(selected.contains(p.key)?SELECT:BG,10));mark.setText(selected.contains(p.key)?"✓":p.favorite?"★":selectionMode?"○":"");mark.setBackground(bg(selected.contains(p.key)||p.favorite?ACC:BG,14));mark.setTextColor(selected.contains(p.key)||p.favorite?ON_ACC:INK);mark.setVisibility(selectionMode||selected.contains(p.key)||p.favorite?View.VISIBLE:View.GONE);label.setText(getString(R.string.gallery_item_label, selected.contains(p.key)?getString(R.string.selected_prefix):"", p.favorite?getString(R.string.favorite_prefix):"", p.name));}void bind(Photo p){boundPhoto=p;if(thumbJob')
replace(m,'setBackground(bg(selected.contains(p.key)?SELECT:BG,10));String thumbKey','updateSelection();String thumbKey')
# Preserve UI position, decode job, and thumbnail when only the selection state changes.

# 12.3: photo-first screen architecture, on-demand search/filter and compact action lists.
for name,path in {
 "search":"M15.5,15.5L21,21M10.5,3A7.5,7.5 0,1 1,10.49 3",
 "filter":"M4,6H20M7,12H17M10,18H14",
 "more":"M5,12h0.1M12,12h0.1M19,12h0.1"
}.items():
    (res/"drawable"/("sb_top_"+name+".xml")).write_text(f'''<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24"><path android:fillColor="#00000000" android:strokeColor="#FFFFFFFF" android:strokeWidth="1.9" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="{path}"/></vector>''',encoding="utf-8")
replace(m,'boolean compact=true, hubOpen=false, selectionMode=false;','boolean compact=true, hubOpen=false, selectionMode=false, searchOpen=false;')
replace(m,'logo.setContentDescription("SB");add(head,logo,dp(40),dp(40));','logo.setContentDescription("Görünüm ve tema");logo.setOnClickListener(view->appearance());add(head,logo,dp(48),dp(48));')
replace(m,'TextView styleButton=button("☷",false,this::appearance);styleButton.setContentDescription("Görünüm ve tema");add(head,styleButton,dp(46),dp(46));TextView menuButton=button("•••",false,this::menu);menuButton.setContentDescription("Diğer araçlar");add(head,menuButton,dp(46),dp(46));','add(head,topIcon(R.drawable.sb_top_search,"Ara",this::toggleSearch),dp(48),dp(48));add(head,topIcon(R.drawable.sb_top_filter,"Filtre",this::filterMenu),dp(48),dp(48));add(head,topIcon(R.drawable.sb_top_more,"Diğer araçlar",this::menu),dp(48),dp(48));')
replace(m,' void build(){',''' ImageView topIcon(int icon,String description,Runnable run){
  ImageView v=new ImageView(this);v.setImageResource(icon);v.setColorFilter(INK);v.setScaleType(ImageView.ScaleType.CENTER_INSIDE);v.setPadding(dp(12),dp(12),dp(12),dp(12));v.setContentDescription(description);v.setOnClickListener(x->run.run());return v;
 }
 void toggleSearch(){
  if(busy)return;if(selectionMode||!selected.isEmpty()){selectionMode=false;selected.clear();}
  if(searchOpen){searchOpen=false;search.setText("");query="";hideKeyboard();refresh();return;}
  if(hubOpen||filter==10){openTab(0);}
  searchOpen=true;refresh();search.requestFocus();
  ((android.view.inputmethod.InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).showSoftInput(search,android.view.inputmethod.InputMethodManager.SHOW_IMPLICIT);
 }
 void hideKeyboard(){search.clearFocus();((android.view.inputmethod.InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(search.getWindowToken(),0);}
 void filterMenu(){if(busy)return;new AlertDialog.Builder(this).setTitle("Fotoğrafları filtrele").setItems(FILTERS,(d,n)->{searchOpen=false;hideKeyboard();browse(n);}).setNegativeButton("Kapat",null).show();}
 void build(){''')
replace(m,'search.setVisibility(!hubOpen&&!choosing?View.VISIBLE:View.GONE);','search.setVisibility(!hubOpen&&!choosing&&searchOpen?View.VISIBLE:View.GONE);')
replace(m,'chipScroll.setVisibility(!hubOpen&&!choosing?View.VISIBLE:View.GONE);','chipScroll.setVisibility(View.GONE);')
replace(m,'search.setVisibility(hubOpen?View.GONE:View.VISIBLE);chipScroll.setVisibility(hubOpen?View.GONE:View.VISIBLE);','search.setVisibility(!hubOpen&&searchOpen?View.VISIBLE:View.GONE);chipScroll.setVisibility(View.GONE);summary.setVisibility(partial()?View.VISIBLE:View.GONE);')
replace(m,'tab=n;selectionMode=false;selected.clear();','tab=n;searchOpen=false;hideKeyboard();selectionMode=false;selected.clear();')
replace(m,'if(tab!=0&&!hubOpen){openTab(tab);return;}','if(searchOpen){searchOpen=false;search.setText("");query="";hideKeyboard();refresh();return;}if(tab!=0&&!hubOpen){openTab(tab);return;}')
replace(m,'status.setMaxLines(2);add(root,status,-1,-2);','status.setMaxLines(2);status.setVisibility(View.GONE);add(root,status,-1,-2);')
replace(m,'busy=true;cancel=false;status.setText(s);','busy=true;cancel=false;status.setVisibility(View.VISIBLE);status.setText(s);')
replace(m,'progress.setVisibility(View.GONE);status.setText(s);if(permissionRefreshPending)','progress.setVisibility(View.GONE);status.setText(s);status.setVisibility(s.startsWith("Çekim tarihlerini doğrulamak")||s.isEmpty()?View.GONE:View.VISIBLE);if(permissionRefreshPending)')
replace(m,'else status.setText(R.string.access_removed);','else {status.setText(R.string.access_removed);status.setVisibility(View.VISIBLE);}')
# A single header conveys context; remove duplicate section titles and decorative explanatory cards.
replace(m,'void section(String title,String desc){TextView t=text(title,20,INK);t.setTypeface(null,Typeface.BOLD);add(hub,t,-1,-2);}','void section(String title,String desc){hub.setContentDescription(title);}')
replace(m,'box.setBackground(bg(PANEL,18));box.setPadding(dp(14),dp(15),dp(14),dp(15));box.setGravity(Gravity.CENTER_VERTICAL);','box.setBackground(bg(PANEL,10));box.setPadding(dp(14),dp(11),dp(14),dp(11));box.setMinimumHeight(dp(52));box.setGravity(Gravity.CENTER_VERTICAL);')
replace(m,'TextView a=text(name,16,INK);a.setTypeface(null,Typeface.BOLD);','TextView a=text(name,15,INK);a.setTypeface(null,Typeface.NORMAL);')
replace(m,'TextView v=text(amount+"  ›",13,ACC);','TextView v=text(amount.isEmpty()?"›":amount+"  ›",12,MUTED);')
# Keep date recovery and trash visible early in cleaning, with less-important tools further down.
replace(m,'tile("Hızlı temizle","Sağa koru, sola çöp adayı","Başla",this::reviewMenu);','tile("Hızlı temizle","Sağa koru, sola çöp adayı","Başla",this::reviewMenu);tile("Çöp kutusu","Android üzerinden geri yükle","",()->browse(10));tile("Tarih onarımı","","",()->openTab(3));')
replace(m,'tile("Videolar","WhatsApp, büyük videolar ve benzerlik","",extra::videos);tile("Çöp kutusu","Android üzerinden geri yükle","",()->browse(10));','tile("Videolar","WhatsApp, büyük videolar ve benzerlik","",extra::videos);')
# Keep useful menu functions without putting the product name on the page.
replace(m,'setTitle("SB Galeri araçları")','setTitle("Ayarlar ve araçlar")')

# 12.3.1: Android 16 compact-screen audit showed a wrapped library heading.
# Keep 48dp touch targets, while reducing the title to a single adaptive line.
replace(m,'title=text("Fotoğraflar",20,INK);title.setTypeface(null,Typeface.BOLD);labels.addView(title);','title=text("Fotoğraflar",17,INK);title.setTypeface(null,Typeface.BOLD);title.setSingleLine(true);title.setEllipsize(android.text.TextUtils.TruncateAt.END);title.setAutoSizeTextTypeUniformWithConfiguration(12,17,1,android.util.TypedValue.COMPLEX_UNIT_SP);labels.addView(title);')
# Keep the archive grid content dominant and avoid truncating long filter titles.
replace(m,'title.setText(hubOpen?new String[]{"Fotoğraflar","Albümler","Temizlik","Tarih onarımı"}[tab]:filter==0?"Fotoğraflar":FILTERS[filter]);','String screenTitle=hubOpen?new String[]{"Fotoğraflar","Albümler","Temizlik","Tarih"}[tab]:filter==0?"Fotoğraflar":FILTERS[filter];title.setText(screenTitle);title.setContentDescription(screenTitle);')

# 12.3.2: avoid full archive traversal for an empty selection.

# 12.3.5: approved SB gallery artwork, bundled locally without network access.
import base64
logo_bytes = base64.b64decode('UklGRh4LAABXRUJQVlA4IBILAACQLwCdASqQAJAAPoE4l0klIyIhJ5UcQKAQCUEOADCSBpet0ljVWyfRLt8PMp50fnd+lv1Lm9B1qi0Ke9OBXgBeuuCrAF3oXyPm1pj9ADxUdDX1P7CH68ell7HvRgNPrdbbs1oBXv7JPgow4IseNv3S05HXph9KKc5sjuXpUMtadOSS6r4f52cT+v7SGuSZkAva0P1STnT+YSPu0EvDGebb9UG1CQ7RQmRa5fr/sZy0LC1kXBwwHR9k0Eae5yEHDr9gibQz8yuPoe5O0gmxY5fP28xm8UVgWIfb+LOJphYNtUUNGfLbEFnKBZWindQb+oDGflsJWStohrfwJu6RPlgMpc7riEHn0Fk+v2ctgSy4FrbrPK50/g/bV70/WUXLVvshY51Oit1Jerl57NwbSV/5BE/8m4+A3WzJ9lXcz0Wd2dcBXDvj6GqIxEP7QfhH9jhGQHa+DoSfJ2zq4+r3MJg/32rTLVNbHQjFt4a66pQurwXSdnWz4H6dh6THUqdy8oQ3/3N7QAD+/vWpiyJFz/ax9GJERDLR/aX9JOqGWX5PAJzVrnI4tDmR8iFaz5aHck5rvWc6kTpRLX8wGy/tNN+CjjWcQ/lWo53OENZGJhoNxxavzCueDzg36LSmtvi6Kdz/pGjwtmRSLVrp0ntdarvYnkzn0d+3c+ClDCq/jg940NB/T/pCl3L28AmOdF2mrMIXwdk4P4l86ynZIYJfmsynV2PgoidydDmNUKpIibc5ksw5PjaqtsOBfnkVO/sohfkuKXhWEvKgWe1HQJ7ziOQFxeiYaqlfo0i5TGn3La1E0Wy3CM5zkrM5g3lr0cywnPrxpRnIbFijQHgfROli6UK9vs9AygAb12k63RljkzuYreYdUf7SBV90JjC2bTpOp8ywJsnIP64RaMU6eI8hnn3O5ZH1U06sVZcgdKDtPIF2L/UQSZT6xYIO95yw0q1t3eIuSMdaO1B+ImAjNHkZPSoa2+lb9kiXByfd1VBWgaty6jSlDMeaMnd86S3ANt8xi4FS5sLf0pjcQKX3Sn3iymuNADh1/bQh68WTMw4Na0JJbrmLOcuvkp0IvNMntoOQV4miQ4ChJyVUKtUJ+S5qxi0QL/11og+EShsIN5sCoG/Rn0jlMvf4j7/0rq7bhtS6od1qjBxxZVWlhYvqaf5ySCjjwyF7ywAgwc27b0Gsw9GH/iDMvOkwbScP9ibelKwJ/KixPgp4bu6WiBV6Fd8GOXlWAQLLtgqFQQ6Kq0mIYHUM2+iJdsZ8DOMVHOF083w9pKRvgHzy5B0WK4gFU6CV3ALhV0sAXQn3wpKnOH9iEDlW3p5J8U5ZvXGMpftAofpE8xaLUSIK+MOYtojiamfyMUKPeth/A5kINBE6/iQrS3tcNGzNzzcJao4sWjOhtKzNhyhKgCxVM7q/AAgEOi/TerQtKllM856P/tfKjvq40am/fI2x21W69XrbSRDBPnCKH5TgetaGf79mH4vnEH+d10HDiigGlWhpTqwGsftQc89vLNFMy46Uy5YrlgrtvqInLxtlxlkg/nBY0muHrQc9/Bn1BLeZ05zUZ+umWufSFNpFFCamlRBDIqqC1+6W9zXpFL2upomNm0iqGQH1PvALk93+72Q/VNbGdK+td5FjjqkuLBk+hf5+xyC0g/72Bx+xnHFNb6GaHcDMPCXhw/C2tDM4D77GyjMIKxtW8flbFvZHtz1VbT9C87GhpdwSIIv4+eS4KqD1NK0j8SbT3XwxMu4r4wUBtUtthTvd6I1X6SWjRGrF7DyQbAhenreuvnrdi6UQb2dOxTLsgSRlEwJihE8zLVQFNwbOvZuCX9WCowIiKJuIBt7z6s5y+GWBa7D52Wxc+9M70+g9oZKhA/I2LIjKUtJ6Xn8SJ/BHqEKoZ9vWAYFKzLVjAvIH3skGeEtrokcxMvWZQQVTZAZJZzrB+zJS06penJoBscPtC9Yt3mPTSCOSYZm55H13nWx0vwLvwsa/zI5Ap859xVeT/oZN93QXiEOQUs3QWN9HU5XO8r3ncbtP0ugqdLC+7yCmISZeV9TSrfrIndsjVexgI/Lma5MlwPMbn3W+6XE5BveNQc5kttVYMfjrt3P4w30XxfuYoXm6frNrZP0Kuc+4+WnT5vftdjulgKhcdI4xiAGS1c6MXwFsjOIsU3JnTjWM4j7I6ooKlmgPRImL5CXfmCE8SRjDV+6XlrDH6HJWG//q51DuUtcOwjQNukZ3cJBdP2ZfExxXHzoS3tsapd0eeYsLU7p7x4uYzHA39EZ+fJdloimqrtQONOXd7ISe4kJLWRlnuHJD/dvYzFcVIGVYi1E1XIS42QCY2FRzBhD5k3OPcc3WCYYv1je3oUZCeYu1eQeW3ARS+PpPBBLNzqrXFfrv8LyNxjpNy/8+y7lQH8jk8prBxhrAPYuK2KKhkOwtJu9SOn831MtvlhAvamAyMItdyvGFqW5jOi5U2HCRc1gL4mCh/wehRinxN8YqYpd1/KytXs8mqT2WAhuS3Eka8g+kk4lmK093Dx8rz9OdCxT6hL3rOuQOCPELM2eZtc5xqvJk52ymLhItgP8h9WvDEpK2muguy7XXsLWqCdpj3q5s8zi4uHILZ5drB6GiTIsHeDO/9PSmzY79AUXLu6aG/o/zp/mkftJdXJtcUeRqUFPRN4j0qLauT0xaTq8M/Fdg977ApSdbg/ErGzTVzxTs6+mjtQ8avdxng1P8BNkSqmzGPYnVbxqrWCFQD9c7fwvPmWzeH7Y7IiDiNPkjA+jkXcS6M6gHVgw5DjT+pO0qC/UmUDEhl9lcCKBPxrvT4cB9AB1vL9v6dvumIYyNZldB6jo8oeQNW7EA10Uo6Krumda52KH3xFJfaWSiJdgcOAuIVmSpqdynQiglvjjXLXDaU2Z9uPnL87vWzw5voMalnZPiPvKf8HmqiWkjQaLEmTkULNc81/jFnihJ9UdKtA9fC6wuGngjOcWIeOoXNJWhCpba2/OdnEIuHbL+AmE7IwuFy8U9j4Zbta1v6slJhd9+6cNsu0rvCnKtp4kW81p2HQnF/8d5w7/0keyApK/RHykezkUv+w16L9/t64LKDQTyVOPiPt/aSZ3cx2tVetTmSzDWfeWvDK1Kl5KIimA12ZJvTO54Nomk9DLHb3lSXHfYAvZJFWJu0kEtBzr3mX3fUkgNfIILTGwnM1BD+CHqEnwUJ4Al0ib+xGmF5SN610WwGF4t7S2PL17kTzU1ft/N7kwCfkmp2Fe6IGesWHElRO8TqIEaYo4ZhCX3q56BVwkPJrFV0cQuw9r8qMwjEXVtX7kJMrrfqOzPjsqpy5mQS2KDJVtUv6crtyKgBITdFGW5N9m4PuZICIOPO8zqhz4Fz6SJGsEK9rJdxD7KpEMkF8Vf0rmT0ujveh/5nYV7UfTz2UyfUs/pvsZVzifmMB/9mQe3jEBmTzF85E0Vk5SdVoo4i2bhIB4qUWfywYxzAylM8Aa+dXJioKXNVxp65DidC7bPBtBNUH0sVtz2/Z7JoG7TiGvUFCrlLyDKLFr1KLjCQLP5NYmNtJOsy6Se68AHTmbfqNX+bX6Owi0UGaM4OlzYmLQ5xfVy+8/YkUCaLjEcYldKqfwSEj9pHz6wSyEhZQiEcZT0en5KESBv/BMKKJyWU2G8uhKHbshXDsNk6iEEXqdvuKaLEYhL8CNI6FunVJUvJHyu8pLdMTcECznzeY6Bp7YHBXHD0/79zpN0BFf/BlaYAXkecE8f5Sw8voCYtEik4MI36niWEd2b08hfnNxIJJ362wgAAA==', validate=True)
assert len(logo_bytes) == 2854 and logo_bytes[:4] == b'RIFF' and logo_bytes[8:12] == b'WEBP'
logo_dir = res / 'drawable-xxhdpi'
logo_dir.mkdir(parents=True, exist_ok=True)
(logo_dir / 'ic_launcher.webp').write_bytes(logo_bytes)
(res / 'drawable/ic_launcher.xml').unlink()

# Preserve visible ordering while collecting sparse selections without scanning the archive.
selection_source=m.read_text(encoding="utf-8")
selection_start=selection_source.index("ArrayList<Photo> selection(){")
selection_end=selection_source.index("}",selection_start)+1
selection_old=selection_source[selection_start:selection_end]
# Use a balanced-brace scan, since the original method may contain nested blocks.
selection_depth=0
for selection_end in range(selection_start+selection_old.index("{"),len(selection_source)):
    if selection_source[selection_end]=="{": selection_depth+=1
    elif selection_source[selection_end]=="}":
        selection_depth-=1
        if selection_depth==0: break
selection_old=selection_source[selection_start:selection_end+1]
# Only replace the known simple collection method; fail closed if its behavior changes.
import re
assert re.fullmatch(r'ArrayList<Photo> selection\(\)\s*\{\s*ArrayList<Photo> list=new ArrayList<>\(\);\s*for\(Photo p:shown\)\s*if\(selected.contains\(p.key\)\)\s*list.add\(p\);\s*return list;\s*\}',selection_old), selection_old
replace(m,selection_old,"ArrayList<Photo> selection(){return OrderedSelection.collect(shown,selected,selectionIndex,selectionPosition,p->p.key); }")

# Adaptive selection: sparse queries use the index; dense queries preserve order in one pass.
(src/"OrderedSelection.java").write_text("""package com.mihenk.galeri;
import java.util.*;
import java.util.function.Function;
final class OrderedSelection {
 static <T> ArrayList<T> collect(List<T> visible, Set<String> selected, Map<String,T> index, Map<String,Integer> positions, Function<T,String> key) {
  ArrayList<T> result=new ArrayList<>();
  if(selected.isEmpty())return result;
  if(selected.size()>visible.size()/8){
   for(T item:visible)if(selected.contains(key.apply(item)))result.add(item);
  }else{
   for(String id:selected){T item=index.get(id);if(item!=null)result.add(item);}
   result.sort(Comparator.comparingInt(item->positions.get(key.apply(item))));
  }
  return result;
 }
}
""",encoding="utf-8")
# Run a host-JVM regression on the actual production helper, not a mock implementation.
(root/"tests/OrderedSelectionTest.java").write_text("""package com.mihenk.galeri;
import java.util.*;
public class OrderedSelectionTest {
 public static void main(String[] args){
  ArrayList<String> visible=new ArrayList<>();
  HashMap<String,String> index=new HashMap<>();
  HashMap<String,Integer> positions=new HashMap<>();
  for(int i=0;i<100000;i++){String id="photo-"+i;visible.add(id);index.put(id,id);positions.put(id,i);}
  for(int count:new int[]{0,3,10000,12500,12501,100000}){
   Set<String> selected=new HashSet<>();
   for(int i=0;i<count;i++)selected.add(visible.get(99999-i));
   selected.add("missing");
   ArrayList<String> expected=new ArrayList<>();
   for(String id:visible)if(selected.contains(id))expected.add(id);
   ArrayList<String> actual=OrderedSelection.collect(visible,selected,index,positions,id->id);
   if(!actual.equals(expected))throw new AssertionError("selection mismatch "+count);
   System.out.println("PASS ordered selection: archive=100000 selected="+count);
  }
  if(!OrderedSelection.collect(visible,Collections.emptySet(),index,positions,id->id).isEmpty())throw new AssertionError("empty selection");
 }
}
""",encoding="utf-8")
run_script=root/"tests/run.sh"
with run_script.open("a",encoding="utf-8") as f:
    f.write('\n( set -e; tmp=$(mktemp -d); trap \'rm -rf "$tmp"\' EXIT; javac -d "$tmp" app/src/main/java/com/mihenk/galeri/OrderedSelection.java tests/OrderedSelectionTest.java; java -cp "$tmp" com.mihenk.galeri.OrderedSelectionTest )\n')

# Bundled on-device face detection. No identity matching, cloud calls, or media writes.
replace(m,'tile("Videolar","WhatsApp, büyük videolar ve benzerlik","",extra::videos);','tile("Videolar","WhatsApp, büyük videolar ve benzerlik","",extra::videos);tile("Yüz algılama","Cihaz içi model","",this::faceDetectionMenu);tile("AI fotoğraf arama","Cihaz içi görüntü etiketleri","",this::labelSearchMenu);')
replace(m," void startScan(boolean visual){",''' void labelSearchMenu(){
  if(busy||!hasPermission())return;
  android.widget.EditText query=new android.widget.EditText(this);
  query.setHint("Örn. kedi, köpek, çiçek");
  new AlertDialog.Builder(this).setTitle("AI fotoğraf arama").setMessage("Desteklenen Türkçe sözcükler ve İngilizce model etiketleriyle cihazda arama yapar. Fotoğraflar gönderilmez.").setView(query).setNegativeButton("Vazgeç",null).setPositiveButton("Ara",(d,n)->{
   if(busy||!hasPermission())return;
   String term=query.getText().toString().trim();if(term.isEmpty())return;
   ArrayList<Photo> work=new ArrayList<>();for(Photo p:all)if(!p.trashed)work.add(p);
   FaceScan.show(this,work,term);
  }).show();
 }
 void faceDetectionMenu(){
  if(busy||!hasPermission())return;
  new AlertDialog.Builder(this).setTitle("Yüz algılama")
   .setMessage("Fotoğraflar cihazda incelenir. Yüz bulunan fotoğraflar listelenir; kimlik veya kişi eşleştirmesi yapılmaz. Dosyalar değiştirilmez.")
   .setNegativeButton("Vazgeç",null).setPositiveButton("Tara",(d,n)->{
    if(busy||!hasPermission())return;
    ArrayList<Photo> work=new ArrayList<>();
    for(Photo p:all)if(!p.trashed)work.add(p);
    FaceScan.show(this,work);
   }).show();
 }
 void startScan(boolean visual){''')
(src/"FaceScan.java").write_text("""package com.mihenk.galeri;
import android.app.AlertDialog;
import android.graphics.Bitmap;
import android.os.CancellationSignal;
import android.util.Size;
import android.widget.TextView;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.face.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

final class FaceScan {
 static void show(MainActivity a,List<MainActivity.Photo> photos){show(a,photos,null);}
 static void show(MainActivity a,List<MainActivity.Photo> photos,String term){
  AtomicBoolean cancelled=new AtomicBoolean();
  CancellationSignal signal=new CancellationSignal();
  Runnable cancel=()->{cancelled.set(true);signal.cancel();};
  TextView progress=new TextView(a);
  progress.setPadding(a.dp(24),a.dp(20),a.dp(24),a.dp(20));
  progress.setText(term==null?"Yüzler inceleniyor…":"Fotoğraflar inceleniyor…");
  AlertDialog dialog=new AlertDialog.Builder(a).setTitle(term==null?"Yüz algılama":"AI fotoğraf arama").setView(progress)
   .setNegativeButton("İptal",(d,n)->cancel.run()).create();
  dialog.setOnCancelListener(d->cancel.run());
  dialog.show();
  if(term==null){progress.setOnClickListener(view->{Map<Integer,LinkedHashSet<MainActivity.Photo>> saved=loadPeople(a,photos);if(!saved.isEmpty()){cancel.run();dialog.dismiss();showPeople(a,saved);}});progress.setText(R.string.sb_ai_saved_hint);}
  new Thread(()->{
   ArrayList<MainActivity.Photo> hits=new ArrayList<>(),single=new ArrayList<>(),multiple=new ArrayList<>();
   int errors=0,done=0;
   FaceDetector detector=null;
   com.google.mlkit.vision.label.ImageLabeler labeler=null;
   LabelIndex index=null;
   FaceEmbeddingModel embedding=null;
   FaceGroups groups=new FaceGroups(128,.85,2000);
   Map<Integer,LinkedHashSet<MainActivity.Photo>> people=new LinkedHashMap<>();
   try{
    if(term==null)embedding=openEmbedding(a);
    if(term!=null)index=new LabelIndex(a);
    if(term!=null)labeler=com.google.mlkit.vision.label.ImageLabeling.getClient(new com.google.mlkit.vision.label.defaults.ImageLabelerOptions.Builder().setConfidenceThreshold(.75f).build());
    else detector=FaceDetection.getClient(new FaceDetectorOptions.Builder().setPerformanceMode(FaceDetectorOptions.PERFORMANCE_MODE_FAST).build());
    for(MainActivity.Photo p:photos){
     if(cancelled.get()||a.isDestroyed()||a.isFinishing()||!a.hasPermission())break;
     Bitmap b=null;
     try{
      if(index!=null){
       String[] cached=index.get(p.uri.toString(),p.size,p.filedate);
       if(cached!=null){for(String label:cached)if(LabelTerms.matches(term,label)){hits.add(p);break;}final int scanned=++done;if(scanned%8==0||scanned==photos.size())a.runOnUiThread(()->{if(dialog.isShowing())progress.setText(a.getString(R.string.sb_ai_progress,scanned,photos.size()));});continue;}
      }
      b=a.getContentResolver().loadThumbnail(p.uri,new Size(1024,1024),signal);
      if(cancelled.get())break;
      final Bitmap input=b;
      if(term!=null){
       com.google.android.gms.tasks.Task<List<com.google.mlkit.vision.label.ImageLabel>> labels=labeler.process(InputImage.fromBitmap(input,0));
       labels.addOnCompleteListener(Runnable::run,t->input.recycle());b=null;
       ArrayList<String> detected=new ArrayList<>();
       for(com.google.mlkit.vision.label.ImageLabel label:Tasks.await(labels,30,TimeUnit.SECONDS))detected.add(label.getText());
       if(!cancelled.get()){index.put(p.uri.toString(),p.size,p.filedate,detected);for(String label:detected)if(LabelTerms.matches(term,label)){hits.add(p);break;}}
      }else{
      com.google.android.gms.tasks.Task<List<Face>> task=detector.process(InputImage.fromBitmap(input,0));
      List<Face> found;
      try{found=Tasks.await(task,30,TimeUnit.SECONDS);}
      catch(Exception ex){task.addOnCompleteListener(Runnable::run,t->input.recycle());b=null;throw ex;}
      int faces=found.size();
      for(Face face:found){
       if(cancelled.get())break;
       android.graphics.Rect rect=new android.graphics.Rect(face.getBoundingBox());
       if(!rect.intersect(0,0,input.getWidth(),input.getHeight())||rect.width()<48||rect.height()<48)continue;
       try{int id=groups.add(embedding.infer(faceInput(input,rect)));people.computeIfAbsent(id,k->new LinkedHashSet<>()).add(p);}
       catch(IllegalStateException ex){errors++;break;}
      }
      if(faces>0&&!cancelled.get()){hits.add(p);(faces==1?single:multiple).add(p);}
      }
     }catch(java.util.concurrent.TimeoutException ex){errors++;break;}
     catch(Exception ex){if(cancelled.get())break;errors++;}
     finally{if(b!=null)b.recycle();}
     final int scanned=++done;
     if(scanned%8==0||scanned==photos.size())a.runOnUiThread(()->{if(dialog.isShowing())progress.setText(a.getString(R.string.sb_ai_progress,scanned,photos.size()));});
    }
   }catch(Exception ex){errors++;}
   finally{if(embedding!=null)embedding.close();if(detector!=null)detector.close();if(labeler!=null)labeler.close();if(index!=null)index.close();}
   if(term==null&&!cancelled.get()&&errors==0&&done==photos.size()&&a.hasPermission())persistPeople(a,people);
   final int failures=errors,processed=done;
   a.runOnUiThread(()->{
    if(a.isDestroyed()||a.isFinishing())return;
    dialog.dismiss();
    if(cancelled.get()||!a.hasPermission())return;
    String summary=hits.size()+(term==null?" fotoğrafta yüz bulundu. ":" eşleşme bulundu. ")+failures+" hata.";
    if(processed!=photos.size())summary+=" Tarama tamamlanamadı ("+processed+" / "+photos.size()+").";
    if(hits.isEmpty()){new AlertDialog.Builder(a).setTitle(term==null?"Yüz algılama":"AI fotoğraf arama").setMessage(summary).setPositiveButton("Kapat",null).show();return;}
    if(term!=null){showResults(a,hits,summary,0);return;}
    final String resultSummary=summary;
    String[] categories={"Tüm yüzlü fotoğraflar ("+hits.size()+")","Tek yüz ("+single.size()+")","Birden fazla yüz ("+multiple.size()+")","Deneysel kişi grupları"};
    new AlertDialog.Builder(a).setTitle(resultSummary).setItems(categories,(d,n)->{
     if(n==3){showPeople(a,people);return;}
     List<MainActivity.Photo> chosen=n==1?single:n==2?multiple:hits;
     if(chosen.isEmpty()){new AlertDialog.Builder(a).setMessage("Bu kategoride fotoğraf bulunamadı.").setPositiveButton("Kapat",null).show();return;}
     showResults(a,chosen,categories[n],0);
    }).setNegativeButton("Kapat",null).show();
   });
  },"sb-face-scan").start();
 }
 private static FaceEmbeddingModel openEmbedding(MainActivity a)throws java.io.IOException{
  try(java.io.InputStream in=a.getAssets().open("models/mobilefacenet.tflite");java.io.ByteArrayOutputStream out=new java.io.ByteArrayOutputStream()){
   byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1){out.write(buf,0,n);if(out.size()>16000000)throw new java.io.IOException("model size");}
   java.nio.ByteBuffer model=java.nio.ByteBuffer.allocateDirect(out.size()).order(java.nio.ByteOrder.nativeOrder());model.put(out.toByteArray());model.rewind();return new FaceEmbeddingModel(model,112,128);
  }
 }
 private static java.nio.ByteBuffer faceInput(Bitmap source,android.graphics.Rect rect){
  Bitmap crop=Bitmap.createBitmap(source,rect.left,rect.top,rect.width(),rect.height());Bitmap scaled=Bitmap.createScaledBitmap(crop,112,112,true);
  try{int[] pixels=new int[112*112];scaled.getPixels(pixels,0,112,0,0,112,112);
   java.nio.ByteBuffer buf=java.nio.ByteBuffer.allocateDirect(3*pixels.length*4).order(java.nio.ByteOrder.nativeOrder());
   for(int c=0;c<3;c++)for(int p:pixels)buf.putFloat(((p>>(16-8*c))&255)/255f);buf.rewind();return buf;
  }finally{if(scaled!=crop&&scaled!=source)scaled.recycle();if(crop!=source)crop.recycle();}
 }
 private static void persistPeople(MainActivity a,Map<Integer,LinkedHashSet<MainActivity.Photo>> people){
  android.util.AtomicFile file=new android.util.AtomicFile(new java.io.File(a.getFilesDir(),"person_groups_v1.json"));
  java.io.FileOutputStream stream=null;
  try{org.json.JSONArray all=new org.json.JSONArray();
   for(LinkedHashSet<MainActivity.Photo> group:people.values()){if(group.size()<2)continue;org.json.JSONArray row=new org.json.JSONArray();for(MainActivity.Photo p:group){org.json.JSONObject entry=new org.json.JSONObject();entry.put("uri",p.uri.toString());entry.put("size",p.size);entry.put("date",p.filedate);row.put(entry);}all.put(row);}
   stream=file.startWrite();stream.write(all.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));file.finishWrite(stream);
  }catch(Exception ex){if(stream!=null)file.failWrite(stream);android.util.Log.w("SBPeople","Could not persist groups",ex);}
 }
 private static Map<Integer,LinkedHashSet<MainActivity.Photo>> loadPeople(MainActivity a,List<MainActivity.Photo> photos){
  Map<Integer,LinkedHashSet<MainActivity.Photo>> result=new LinkedHashMap<>();
  if(!a.hasPermission())return result;
  Map<String,MainActivity.Photo> current=new HashMap<>();for(MainActivity.Photo p:photos)current.put(p.uri.toString(),p);
  try{android.util.AtomicFile file=new android.util.AtomicFile(new java.io.File(a.getFilesDir(),"person_groups_v1.json"));if(file.getBaseFile().length()>4000000)return result;
   org.json.JSONArray all=new org.json.JSONArray(new String(file.readFully(),java.nio.charset.StandardCharsets.UTF_8));
   for(int i=0;i<all.length();i++){org.json.JSONArray row=all.getJSONArray(i);LinkedHashSet<MainActivity.Photo> group=new LinkedHashSet<>();for(int j=0;j<row.length();j++){org.json.JSONObject entry=row.getJSONObject(j);MainActivity.Photo p=current.get(entry.getString("uri"));if(p!=null&&p.size==entry.getLong("size")&&p.filedate==entry.getLong("date"))group.add(p);}if(group.size()>1)result.put(i,group);}
  }catch(Exception ignored){}
  return result;
 }
 private static void showPeople(MainActivity a,Map<Integer,LinkedHashSet<MainActivity.Photo>> people){
  ArrayList<ArrayList<MainActivity.Photo>> albums=new ArrayList<>();
  for(LinkedHashSet<MainActivity.Photo> group:people.values())if(group.size()>1)albums.add(new ArrayList<>(group));
  albums.sort((x,y)->Integer.compare(y.size(),x.size()));
  if(albums.isEmpty()){new AlertDialog.Builder(a).setMessage("Birden fazla fotoğrafta eşleşen grup bulunamadı.").setPositiveButton("Kapat",null).show();return;}
  String[] names=new String[albums.size()];for(int i=0;i<names.length;i++)names[i]="Kişi grubu "+(i+1)+" ("+albums.get(i).size()+")";
  new AlertDialog.Builder(a).setTitle("Deneysel kişi grupları").setItems(names,(d,n)->showResults(a,albums.get(n),names[n],0)).setNegativeButton("Kapat",null).show();
 }
 private static void showResults(MainActivity a,List<MainActivity.Photo> hits,String summary,int start){
  if(a.isDestroyed()||a.isFinishing()||!a.hasPermission())return;
  final int end=Math.min(start+100,hits.size());
  String[] names=new String[end-start];
  for(int i=start;i<end;i++)names[i-start]=hits.get(i).name;
  AlertDialog.Builder page=new AlertDialog.Builder(a).setTitle(summary+" ("+(start+1)+"–"+end+")")
   .setItems(names,(d,n)->{if(a.hasPermission())a.detail(hits.get(start+n));}).setNegativeButton("Kapat",null);
  if(end<hits.size())page.setPositiveButton("Sonraki",(d,n)->showResults(a,hits,summary,end));
  if(start>0)page.setNeutralButton("Önceki",(d,n)->showResults(a,hits,summary,Math.max(0,start-100)));
  page.show();
 }
}
""",encoding="utf-8")

# Face embedding clustering core. It consumes model embeddings only; it is not itself a face recognition model.
(src/"FaceGroups.java").write_text("""package com.mihenk.galeri;
import java.util.*;
final class FaceGroups {
 private final double threshold;
 private final int dimensions;
 private final int maxEmbeddings;
 private int count;
 private final ArrayList<ArrayList<float[]>> groups=new ArrayList<>();
 FaceGroups(int dimensions,double threshold){
  this(dimensions,threshold,10000);
 }
 FaceGroups(int dimensions,double threshold,int maxEmbeddings){
  if(maxEmbeddings<1||dimensions>4096||(long)dimensions*maxEmbeddings>16000000L)throw new IllegalArgumentException("embedding budget");
  this.maxEmbeddings=maxEmbeddings;
  if(dimensions<1||!Double.isFinite(threshold)||threshold<=0||threshold>1)throw new IllegalArgumentException("embedding configuration");
  this.dimensions=dimensions;this.threshold=threshold;
 }
 private float[] normalize(float[] raw){
  if(raw==null||raw.length!=dimensions)throw new IllegalArgumentException("embedding dimensions");
  double sum=0;
  for(float v:raw){if(!Float.isFinite(v))throw new IllegalArgumentException("nonfinite embedding");sum+=(double)v*v;}
  if(sum<=1e-20)throw new IllegalArgumentException("empty embedding");
  float[] out=new float[dimensions];double norm=Math.sqrt(sum);
  for(int i=0;i<dimensions;i++)out[i]=(float)(raw[i]/norm);
  return out;
 }
 private static double cosine(float[] a,float[] b){
  double sum=0;for(int i=0;i<a.length;i++)sum+=(double)a[i]*b[i];return sum;
 }
 // Complete-link assignment avoids merging dissimilar faces through a chain of intermediate matches.
 // The threshold must be calibrated for the actual embedding model before enabling any UI.
 int add(float[] raw){
  if(count>=maxEmbeddings)throw new IllegalStateException("embedding budget exhausted");
  float[] value=normalize(raw);int best=-1;double bestScore=threshold;
  for(int i=0;i<groups.size();i++){
   double score=1;
   for(float[] member:groups.get(i)){score=Math.min(score,cosine(value,member));if(score<threshold)break;}
   if(score>=threshold&&(best<0||score>bestScore)){best=i;bestScore=score;}
  }
  if(best<0){best=groups.size();groups.add(new ArrayList<>());}
  groups.get(best).add(value);count++;return best;
 }
 int size(){return groups.size();}
 int members(int group){return groups.get(group).size();}
 void clear(){for(ArrayList<float[]> group:groups)for(float[] member:group)Arrays.fill(member,0);groups.clear();count=0;}
}
""",encoding="utf-8")
(root/"tests/FaceGroupsTest.java").write_text("""package com.mihenk.galeri;
public class FaceGroupsTest {
 static void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
 static void invalid(FaceGroups g,float[] v){try{g.add(v);throw new AssertionError("accepted invalid embedding");}catch(IllegalArgumentException expected){}}
 public static void main(String[] args){
  FaceGroups g=new FaceGroups(3,.8);
  check(g.add(new float[]{1,0,0})==0,"first group");
  check(g.add(new float[]{.9f,.4f,0})==0,"near embedding");
  check(g.add(new float[]{.6f,.8f,0})==1,"no chain merge");
  check(g.add(new float[]{-1,0,0})==2,"distinct embedding");
  check(g.add(new float[]{2,0,0})==0,"scale invariance");
  invalid(g,new float[]{0,0,0});invalid(g,new float[]{Float.NaN,1,0});invalid(g,new float[]{1,0});
  check(g.size()==3&&g.members(0)==3,"group counts");
  g.clear();check(g.size()==0,"clear");
  FaceGroups bounded=new FaceGroups(3,.8,1);
  bounded.add(new float[]{1,0,0});
  try{bounded.add(new float[]{1,0,0});throw new AssertionError("budget exceeded");}catch(IllegalStateException expected){}
  check(bounded.members(0)==1,"budget preserves group");
  bounded.clear();check(bounded.add(new float[]{1,0,0})==0,"budget reset");
  System.out.println("PASS face embedding clustering: normalization, conservative matching, invalid inputs, clear");
 }
}
""",encoding="utf-8")
with (root/"tests/run.sh").open("a",encoding="utf-8") as f:
    f.write('\n( set -e; tmp=$(mktemp -d); trap \'rm -rf "$tmp"\' EXIT; javac -d "$tmp" app/src/main/java/com/mihenk/galeri/FaceGroups.java tests/FaceGroupsTest.java; java -cp "$tmp" com.mihenk.galeri.FaceGroupsTest )\n')

# Local Turkish aliases for model labels; no inferred labels or translation service.
(src/"LabelTerms.java").write_text("""package com.mihenk.galeri;
import java.util.*;
import java.text.Normalizer;
final class LabelTerms {
 private static final Map<String,String> ALIASES=new HashMap<>();
 static {
  String[][] pairs={{"kedi","cat"},{"köpek","dog"},{"çiçek","flower"},{"araba","car"},{"otomobil","car"},{"yemek","food"},{"dağ","mountain"},{"deniz","sea"},{"ağaç","tree"},{"kuş","bird"},{"gökyüzü","sky"},{"bisiklet","bicycle"},{"uçak","airplane"},{"tekne","boat"},{"kar","snow"},{"plaj","beach"},{"sahil","beach"},{"güneş","sun"},{"ev","house"},{"bina","building"},{"kitap","book"},{"pasta","cake"},{"kahve","coffee"},{"orman","forest"}};
  for(String[] p:pairs)ALIASES.put(normalize(p[0]),p[1]);
 }
 static String normalize(String s){
  return Normalizer.normalize(s.trim().toLowerCase(Locale.ROOT),Normalizer.Form.NFD).replaceAll("\\\\p{M}+","").replace('ı','i');
 }
 static boolean matches(String query,String label){
  String q=normalize(query),l=normalize(label);
  return !q.isEmpty()&&(q.equals(l)||ALIASES.getOrDefault(q,q).equals(l));
 }
}
""",encoding="utf-8")
(root/"tests/LabelTermsTest.java").write_text("""package com.mihenk.galeri;
public class LabelTermsTest {
 public static void main(String[] args){
  if(!LabelTerms.matches(" KÖPEK ","Dog")||!LabelTerms.matches("cicek","Flower")||!LabelTerms.matches("DAĞ","Mountain")||!LabelTerms.matches("cat","Cat")||LabelTerms.matches("kedi","Dog")||LabelTerms.matches("",""))throw new AssertionError("label matching");
  System.out.println("PASS Turkish label aliases");
 }
}
""",encoding="utf-8")
with (root/"tests/run.sh").open("a",encoding="utf-8") as f:
    f.write('\n( set -e; tmp=$(mktemp -d); trap \'rm -rf "$tmp"\' EXIT; javac -d "$tmp" app/src/main/java/com/mihenk/galeri/LabelTerms.java tests/LabelTermsTest.java; java -cp "$tmp" com.mihenk.galeri.LabelTermsTest )\n')

# Private, bounded, versioned label cache. No image bytes are stored.
(src/"LabelIndex.java").write_text("""package com.mihenk.galeri;
import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import org.json.JSONArray;
import java.util.*;
final class LabelIndex extends SQLiteOpenHelper {
 LabelIndex(Context c){super(c.getApplicationContext(),"ai_labels_v1.db",null,1);}
 public void onCreate(SQLiteDatabase db){db.execSQL("CREATE TABLE labels(uri TEXT PRIMARY KEY, bytes INTEGER, modified INTEGER, tags TEXT NOT NULL)");}
 public void onUpgrade(SQLiteDatabase db,int old,int next){db.execSQL("DROP TABLE IF EXISTS labels");onCreate(db);}
 String[] get(String uri,long bytes,long modified){
  if(modified<=0)return null;
  try(Cursor c=getReadableDatabase().query("labels",new String[]{"tags"},"uri=? AND bytes=? AND modified=?",new String[]{uri,Long.toString(bytes),Long.toString(modified)},null,null,null)){
   if(!c.moveToFirst())return null;
   JSONArray a=new JSONArray(c.getString(0));String[] out=new String[a.length()];for(int i=0;i<out.length;i++)out[i]=a.getString(i);return out;
  }catch(Exception e){return null;}
 }
 void put(String uri,long bytes,long modified,List<String> tags){
  if(modified<=0)return;
  try{
   SQLiteDatabase db=getWritableDatabase();ContentValues v=new ContentValues();v.put("uri",uri);v.put("bytes",bytes);v.put("modified",modified);v.put("tags",new JSONArray(tags).toString());
   db.insertWithOnConflict("labels",null,v,SQLiteDatabase.CONFLICT_REPLACE);
   db.execSQL("DELETE FROM labels WHERE rowid IN (SELECT rowid FROM labels ORDER BY rowid DESC LIMIT -1 OFFSET 100000)");
  }catch(Exception e){android.util.Log.w("SBLabelIndex","Cache write unavailable");}
 }
}
""",encoding="utf-8")

# Local inference adapter. No model is shipped until weights and license are verified.
(src/"FaceEmbeddingModel.java").write_text("""package com.mihenk.galeri;
import java.nio.*;
import org.tensorflow.lite.Interpreter;
final class FaceEmbeddingModel implements AutoCloseable {
 private final Interpreter engine;
 private final int dimensions;
 FaceEmbeddingModel(ByteBuffer verifiedModel,int side,int dimensions){
  if(side<1||side>512||dimensions<1||dimensions>4096)throw new IllegalArgumentException("model dimensions");
  Interpreter candidate=new Interpreter(verifiedModel,new Interpreter.Options().setNumThreads(2));
  try{
   if(candidate.getInputTensorCount()!=2||candidate.getOutputTensorCount()!=1||
      !java.util.Arrays.equals(candidate.getInputTensor(0).shape(),new int[]{1,3,side,side})||
      !java.util.Arrays.equals(candidate.getOutputTensor(0).shape(),new int[]{2,dimensions})||
      candidate.getInputTensor(0).dataType()!=org.tensorflow.lite.DataType.FLOAT32||
      !java.util.Arrays.equals(candidate.getInputTensor(1).shape(),new int[]{1,3,side,side})||
      candidate.getInputTensor(1).dataType()!=org.tensorflow.lite.DataType.FLOAT32||
      candidate.getOutputTensor(0).dataType()!=org.tensorflow.lite.DataType.FLOAT32)throw new IllegalArgumentException("unsupported model contract");
  }catch(RuntimeException e){candidate.close();throw e;}
  engine=candidate;this.dimensions=dimensions;
 }
 synchronized float[] infer(ByteBuffer preprocessed){
  if(preprocessed.remaining()!=engine.getInputTensor(0).numBytes()||preprocessed.remaining()!=engine.getInputTensor(1).numBytes())throw new IllegalArgumentException("input size");
  float[][] out=new float[2][dimensions];java.util.Map<Integer,Object> outputs=new java.util.HashMap<>();outputs.put(0,out);engine.runForMultipleInputsOutputs(new Object[]{preprocessed.duplicate().order(ByteOrder.nativeOrder()),preprocessed.duplicate().order(ByteOrder.nativeOrder())},outputs);
  double norm=0;for(float v:out[0]){if(!Float.isFinite(v))throw new IllegalStateException("invalid embedding");norm+=(double)v*v;}
  if(norm<=1e-20)throw new IllegalStateException("empty embedding");
  for(int i=0;i<dimensions;i++)out[0][i]/=(float)Math.sqrt(norm);
  return out[0];
 }
 public synchronized void close(){engine.close();}
}
""",encoding="utf-8")

(src/"RestorationModel.java").write_text("""package com.mihenk.galeri;
import ai.onnxruntime.*;
import java.nio.FloatBuffer;
import java.util.Collections;
final class RestorationModel implements AutoCloseable {
 private final OrtEnvironment env=OrtEnvironment.getEnvironment();
 private final OrtSession session;
 RestorationModel(byte[] model) throws OrtException {
  try(OrtSession.SessionOptions opts=new OrtSession.SessionOptions()){
   opts.setIntraOpNumThreads(2);
   session=env.createSession(model,opts);
  }
 }
 synchronized float[][][][] infer(float[] rgb) throws OrtException {
  if(rgb.length!=3*64*64)throw new IllegalArgumentException("tile dimensions");
  for(float v:rgb)if(!Float.isFinite(v)||v<0||v>1)throw new IllegalArgumentException("RGB range");
  try(OnnxTensor input=OnnxTensor.createTensor(env,FloatBuffer.wrap(rgb),new long[]{1,3,64,64});
      OrtSession.Result result=session.run(Collections.singletonMap("image",input))){
   float[][][][] out=(float[][][][])result.get(0).getValue();
   if(out.length!=1||out[0].length!=3||out[0][0].length!=256||out[0][0][0].length!=256)throw new IllegalStateException("output dimensions");
   return out;
  }
 }
 public synchronized void close() throws OrtException {session.close();}
}
""",encoding="utf-8")

# Explicit preview, never overwrite the original.
replace(v,'a.weight(controls,a.button("Araçlar",false,this::tools));','a.weight(controls,a.button("Araçlar",false,this::tools));a.weight(controls,a.button("AI",false,()->RestorationPreview.show(a,current().uri)));')
(src/"RestorationPreview.java").write_text("""package com.mihenk.galeri;
import android.app.*;
import android.graphics.*;
import android.net.Uri;
import android.util.Size;
import android.widget.ImageView;
import java.io.*;
final class RestorationPreview {
 static void show(MainActivity a,Uri uri){
  ProgressDialog progress=new ProgressDialog(a);progress.setMessage("AI önizleme hazırlanıyor…");progress.setCancelable(false);progress.show();
  new Thread(()->{
   Bitmap result=null,source=null,tile=null;
   try{
    source=ImageDecoder.decodeBitmap(ImageDecoder.createSource(a.getContentResolver(),uri),(decoder,info,src)->{
     long pixels=(long)info.getSize().getWidth()*info.getSize().getHeight();
     if(pixels>1000000L)throw new IllegalArgumentException("full resolution exceeds safe memory budget");
     decoder.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
    });
    byte[] bytes;
    try(InputStream in=a.getAssets().open("models/realesr-general-x4v3.onnx");ByteArrayOutputStream out=new ByteArrayOutputStream()){
     byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1){out.write(buf,0,n);if(out.size()>16000000)throw new IOException("model size");}bytes=out.toByteArray();
    }
    try(RestorationModel model=new RestorationModel(bytes)){
     result=Bitmap.createBitmap(source.getWidth()*4,source.getHeight()*4,Bitmap.Config.ARGB_8888);
     int w=source.getWidth(),h=source.getHeight();
     for(int top=0;top<h;top+=32)for(int left=0;left<w;left+=32){
      if(a.isDestroyed()||a.isFinishing())throw new IOException("cancelled");
      float[] rgb=new float[12288];
      for(int y=0;y<64;y++)for(int x=0;x<64;x++){
       int p=source.getPixel(Math.max(0,Math.min(w-1,left+x-16)),Math.max(0,Math.min(h-1,top+y-16)));
       int i=y*64+x;rgb[i]=Color.red(p)/255f;rgb[4096+i]=Color.green(p)/255f;rgb[8192+i]=Color.blue(p)/255f;
      }
      float[][][] y=model.infer(rgb)[0];int tw=Math.min(32,w-left)*4,th=Math.min(32,h-top)*4;int[] output=new int[tw*th];
      for(int row=0;row<th;row++)for(int col=0;col<tw;col++)output[row*tw+col]=Color.rgb(channel(y[0][row+64][col+64]),channel(y[1][row+64][col+64]),channel(y[2][row+64][col+64]));
      result.setPixels(output,0,tw,left*4,top*4,tw,th);
     }
    }
   }catch(Exception | OutOfMemoryError ex){if(result!=null){result.recycle();result=null;}android.util.Log.w("SBRestoration","Preview failed",ex);}
   finally{if(tile!=null&&tile!=source)tile.recycle();if(source!=null)source.recycle();}
   final Bitmap preview=result;
   a.runOnUiThread(()->{
    if(a.isDestroyed()||a.isFinishing()){if(preview!=null)preview.recycle();return;}
    progress.dismiss();
    if(preview==null){a.toast("AI işlemi başarısız veya fotoğraf 1 MP sınırını aşıyor.");return;}
    ImageView view=new ImageView(a);view.setImageBitmap(preview);view.setAdjustViewBounds(true);view.setContentDescription("AI çözünürlük artırma önizlemesi");
    AlertDialog d=new AlertDialog.Builder(a).setTitle("AI restorasyon (4×)").setView(view).setPositiveButton("Kapat",null).setNeutralButton("Kopyayı kaydet",null).create();
    d.setOnDismissListener(x->{view.setImageDrawable(null);preview.recycle();});d.show();
    d.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener(b->{b.setEnabled(false);Bitmap copy=preview.copy(Bitmap.Config.ARGB_8888,false);new Thread(()->{boolean ok=save(a,copy);copy.recycle();a.runOnUiThread(()->{if(!a.isDestroyed()){a.toast(ok?"AI önizleme kopyası kaydedildi.":"Kaydedilemedi.");if(d.isShowing())b.setEnabled(true);}});},"sb-ai-save").start();});
   });
  },"sb-restoration-preview").start();
 }
 private static boolean save(MainActivity a,Bitmap bitmap){
  android.content.ContentResolver resolver=a.getContentResolver();Uri target=null;
  try{
   android.content.ContentValues values=new android.content.ContentValues();
   values.put(android.provider.MediaStore.Images.Media.DISPLAY_NAME,"SB_AI_"+java.util.UUID.randomUUID()+".png");
   values.put(android.provider.MediaStore.Images.Media.MIME_TYPE,"image/png");
   values.put(android.provider.MediaStore.Images.Media.RELATIVE_PATH,"Pictures/SB GALERI");
   values.put(android.provider.MediaStore.Images.Media.IS_PENDING,1);
   target=resolver.insert(android.provider.MediaStore.Images.Media.EXTERNAL_CONTENT_URI,values);
   if(target==null)return false;
   try(OutputStream out=resolver.openOutputStream(target)){if(out==null||!bitmap.compress(Bitmap.CompressFormat.PNG,100,out))throw new IOException("write failed");}
   values.clear();values.put(android.provider.MediaStore.Images.Media.IS_PENDING,0);
   if(resolver.update(target,values,null,null)!=1)throw new IOException("publish failed");
   return true;
  }catch(Exception e){if(target!=null)try{resolver.delete(target,null,null);}catch(Exception ignored){}return false;}
 }
 private static int channel(float v){if(!Float.isFinite(v))throw new IllegalStateException("invalid model output");return Math.round(Math.max(0,Math.min(1,v))*255);}
}
""",encoding="utf-8")

# Streaming PNG writer: one output strip in memory, compressed bytes on disk.
(src/"DiskPng.java").write_text("""package com.mihenk.galeri;
import java.io.*;
import java.util.zip.*;
final class DiskPng implements Closeable {
 private final DataOutputStream out;
 private final Deflater deflater=new Deflater(3);
 private final int width,height;
 private int rows;
 private boolean finished;
 private final byte[] compressed=new byte[32768];
 DiskPng(File file,int width,int height)throws IOException{
  if(width<=0||height<=0||width>32768||height>32768)throw new IllegalArgumentException("dimensions");
  this.width=width;this.height=height;
  out=new DataOutputStream(new BufferedOutputStream(new FileOutputStream(file)));
  try{out.writeLong(0x89504e470d0a1a0aL);ByteArrayOutputStream bytes=new ByteArrayOutputStream();DataOutputStream header=new DataOutputStream(bytes);header.writeInt(width);header.writeInt(height);header.write(new byte[]{8,2,0,0,0});chunk("IHDR",bytes.toByteArray(),13);}
  catch(IOException e){out.close();deflater.end();throw e;}
 }
 private void chunk(String type,byte[] data,int n)throws IOException{
  byte[] tag=type.getBytes(java.nio.charset.StandardCharsets.US_ASCII);CRC32 crc=new CRC32();crc.update(tag);crc.update(data,0,n);out.writeInt(n);out.write(tag);out.write(data,0,n);out.writeInt((int)crc.getValue());
 }
 void row(int[] pixels,int offset)throws IOException{
  if(finished||rows>=height||offset<0||pixels.length-offset<width)throw new IllegalArgumentException("row");
  byte[] raw=new byte[1+width*3];for(int x=0;x<width;x++){int p=pixels[offset+x];raw[1+3*x]=(byte)(p>>16);raw[2+3*x]=(byte)(p>>8);raw[3+3*x]=(byte)p;}
  deflater.setInput(raw);while(!deflater.needsInput()){int n=deflater.deflate(compressed);if(n>0)chunk("IDAT",compressed,n);}rows++;
 }
 void finish()throws IOException{
  if(finished||rows!=height)throw new IOException("incomplete PNG");
  deflater.finish();while(!deflater.finished()){int n=deflater.deflate(compressed);if(n>0)chunk("IDAT",compressed,n);}
  chunk("IEND",new byte[0],0);out.flush();finished=true;
 }
 public void close()throws IOException{try{out.close();}finally{deflater.end();}}
}
""",encoding="utf-8")

# Replace the RAM-only preview with regional decoding and a disk-backed PNG.
(src/"RestorationPreview.java").write_text("""package com.mihenk.galeri;
import android.app.*;
import android.graphics.*;
import android.net.Uri;
import java.io.*;
import java.util.concurrent.atomic.AtomicBoolean;
final class RestorationPreview {
 static void show(MainActivity a,Uri uri){
  new AlertDialog.Builder(a).setTitle("AI restorasyon 4×").setMessage("Tam boyutlu PNG kopyası oluşturulur. İşlem uzun sürebilir ve disk alanı kullanır.").setNegativeButton("İptal",null).setPositiveButton("Başlat",(d,n)->run(a,uri)).show();
 }
 private static void run(MainActivity a,Uri uri){
  AtomicBoolean cancel=new AtomicBoolean();
  ProgressDialog progress=new ProgressDialog(a);progress.setMessage("AI işleniyor…");progress.setProgressStyle(ProgressDialog.STYLE_HORIZONTAL);progress.setMax(100);progress.setCancelable(false);progress.setButton(ProgressDialog.BUTTON_NEGATIVE,"İptal",(d,n)->cancel.set(true));progress.show();
  new Thread(()->{
   File temp=null;boolean ok=false;
   try{
    temp=File.createTempFile("sb-ai-",".png",a.getCacheDir());
    byte[] bytes;
    try(InputStream in=a.getAssets().open("models/realesr-general-x4v3.onnx");ByteArrayOutputStream out=new ByteArrayOutputStream()){
     byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1){out.write(buf,0,n);if(out.size()>16000000)throw new IOException("model size");}bytes=out.toByteArray();
    }
    try(android.os.ParcelFileDescriptor fd=a.getContentResolver().openFileDescriptor(uri,"r");RestorationModel model=new RestorationModel(bytes)){
     if(fd==null)throw new IOException("source");
     BitmapRegionDecoder decoder=BitmapRegionDecoder.newInstance(fd.getFileDescriptor(),false);
     try{
      int rw=decoder.getWidth(),rh=decoder.getHeight(),o=1;
      try(InputStream exif=a.getContentResolver().openInputStream(uri)){if(exif!=null)o=new androidx.exifinterface.media.ExifInterface(exif).getAttributeInt(androidx.exifinterface.media.ExifInterface.TAG_ORIENTATION,1);}catch(IOException ignored){}
      int w=o>=5&&o<=8?rh:rw,h=o>=5&&o<=8?rw:rh;
      if(w<1||h<1||w>8192||h>8192||(long)w*h>24000000L)throw new IOException("image limit");
      long estimate=(long)w*h*48+16000000L;
      android.os.storage.StorageManager storage=a.getSystemService(android.os.storage.StorageManager.class);
      java.util.UUID volume=storage.getUuidForPath(a.getCacheDir());
      if(storage.getAllocatableBytes(volume)<estimate*2)throw new IOException("disk space");
      storage.allocateBytes(volume,estimate*2);
      try(DiskPng png=new DiskPng(temp,w*4,h*4)){
       for(int top=0;top<h;top+=32){
        int th=Math.min(32,h-top)*4;int[] strip=new int[w*4*th];
        for(int left=0;left<w;left+=32){
         if(cancel.get()||a.isDestroyed()||a.isFinishing())throw new IOException("cancelled");
         int x0=Math.max(0,left-16),y0=Math.max(0,top-16),x1=Math.min(w,left+48),y1=Math.min(h,top+48);
         BitmapFactory.Options opts=new BitmapFactory.Options();opts.inPreferredConfig=Bitmap.Config.ARGB_8888;
         int[] p0=Orientation.raw(x0,y0,rw,rh,o),p1=Orientation.raw(x1-1,y1-1,rw,rh,o);
         int rx=Math.min(p0[0],p1[0]),ry=Math.min(p0[1],p1[1]);
         Bitmap tile=decoder.decodeRegion(new Rect(rx,ry,Math.max(p0[0],p1[0])+1,Math.max(p0[1],p1[1])+1),opts);if(tile==null)throw new IOException("region");
         float[] rgb=new float[12288];
         try{for(int y=0;y<64;y++)for(int x=0;x<64;x++){int[] xy=Orientation.raw(Math.max(0,Math.min(w-1,left+x-16)),Math.max(0,Math.min(h-1,top+y-16)),rw,rh,o);int p=tile.getPixel(xy[0]-rx,xy[1]-ry);int i=y*64+x;rgb[i]=Color.red(p)/255f;rgb[4096+i]=Color.green(p)/255f;rgb[8192+i]=Color.blue(p)/255f;}}finally{tile.recycle();}
         float[][][] y=model.infer(rgb)[0];int tw=Math.min(32,w-left)*4;
         for(int row=0;row<th;row++)for(int col=0;col<tw;col++)strip[row*w*4+left*4+col]=Color.rgb(channel(y[0][row+64][col+64]),channel(y[1][row+64][col+64]),channel(y[2][row+64][col+64]));
        }
        for(int row=0;row<th;row++)png.row(strip,row*w*4);
        final int percent=Math.min(99,(top+32)*100/h);a.runOnUiThread(()->{if(progress.isShowing())progress.setProgress(percent);});
       }
       png.finish();
      }
     }finally{decoder.recycle();}
    }
    if(!cancel.get()&&!a.isDestroyed())ok=publish(a,temp,cancel);
   }catch(Exception|OutOfMemoryError ex){android.util.Log.w("SBRestoration","Disk restoration failed",ex);}
   finally{if(temp!=null)temp.delete();}
   final boolean saved=ok;a.runOnUiThread(()->{if(!a.isDestroyed()&&!a.isFinishing()){progress.dismiss();a.toast(saved?"AI kopyası kaydedildi.":cancel.get()?"İşlem iptal edildi.":"AI işlemi başarısız: biçim, boyut veya disk alanını kontrol edin.");}});
  },"sb-ai-disk").start();
 }
 private static boolean publish(MainActivity a,File file,AtomicBoolean cancel){
  android.content.ContentResolver resolver=a.getContentResolver();Uri target=null;
  try{
   android.content.ContentValues values=new android.content.ContentValues();
   values.put(android.provider.MediaStore.Images.Media.DISPLAY_NAME,"SB_AI_"+java.util.UUID.randomUUID()+".png");
   values.put(android.provider.MediaStore.Images.Media.MIME_TYPE,"image/png");values.put(android.provider.MediaStore.Images.Media.RELATIVE_PATH,"Pictures/SB GALERI");values.put(android.provider.MediaStore.Images.Media.IS_PENDING,1);
   target=resolver.insert(android.provider.MediaStore.Images.Media.EXTERNAL_CONTENT_URI,values);if(target==null)return false;
   try(InputStream in=new FileInputStream(file);OutputStream out=resolver.openOutputStream(target)){if(out==null)throw new IOException("output");byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1){if(cancel.get())throw new IOException("cancelled");out.write(buf,0,n);}}
   if(cancel.get())throw new IOException("cancelled");values.clear();values.put(android.provider.MediaStore.Images.Media.IS_PENDING,0);if(resolver.update(target,values,null,null)!=1)throw new IOException("publish");return true;
  }catch(Exception e){if(target!=null)try{resolver.delete(target,null,null);}catch(Exception ignored){}return false;}
 }
 private static int channel(float v){if(!Float.isFinite(v))throw new IllegalStateException("invalid output");return Math.round(Math.max(0,Math.min(1,v))*255);}
}
""",encoding="utf-8")

(src/"Orientation.java").write_text("""package com.mihenk.galeri;
final class Orientation {
 static int[] raw(int x,int y,int w,int h,int o){
  switch(o){case 2:return new int[]{w-1-x,y};case 3:return new int[]{w-1-x,h-1-y};case 4:return new int[]{x,h-1-y};case 5:return new int[]{y,x};case 6:return new int[]{y,h-1-x};case 7:return new int[]{w-1-y,h-1-x};case 8:return new int[]{w-1-y,x};default:return new int[]{x,y};}
 }
}
""",encoding="utf-8")
(root/"tests/DiskPngTest.java").write_text("""package com.mihenk.galeri;
import java.io.*;
import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
public class DiskPngTest {
 public static void main(String[] args)throws Exception{
  File f=File.createTempFile("sb-png",".png");
  try{try(DiskPng png=new DiskPng(f,3,2)){png.row(new int[]{0xff0000,0x00ff00,0x0000ff},0);png.row(new int[]{0xffffff,0,0x123456},0);png.finish();}
   BufferedImage b=ImageIO.read(f);if(b==null||b.getWidth()!=3||b.getHeight()!=2||(b.getRGB(2,1)&0xffffff)!=0x123456||(b.getRGB(0,0)&0xffffff)!=0xff0000)throw new AssertionError("PNG round trip");
   int[][] expected={{0,0},{2,0},{2,1},{0,1},{0,0},{0,1},{2,1},{2,0}};
   for(int o=1;o<=8;o++){int[] p=Orientation.raw(0,0,3,2,o);if(!java.util.Arrays.equals(p,expected[o-1]))throw new AssertionError("orientation "+o);}
  }finally{f.delete();}
 }
}
""",encoding="utf-8")
with run_script.open("a",encoding="utf-8") as f:
    f.write('\n( set -e; tmp=$(mktemp -d); trap \'rm -rf "$tmp"\' EXIT; javac -d "$tmp" app/src/main/java/com/mihenk/galeri/DiskPng.java app/src/main/java/com/mihenk/galeri/Orientation.java tests/DiskPngTest.java; java -cp "$tmp" com.mihenk.galeri.DiskPngTest )\n')

# Platform instrumentation runner, no additional network permission.
replace(root/"app/build.gradle","defaultConfig {","defaultConfig {\n testInstrumentationRunner 'androidx.test.runner.AndroidJUnitRunner';\n")
testdir=root/"app/src/androidTest/java/com/mihenk/galeri"
testdir.mkdir(parents=True,exist_ok=True)
(testdir/"AiRuntimeTest.java").write_text("""package com.mihenk.galeri;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import static org.junit.Assert.*;
import java.io.*;
import java.nio.*;
public class AiRuntimeTest {
 private byte[] asset(String name)throws Exception{
  try(InputStream in=InstrumentationRegistry.getInstrumentation().getTargetContext().getAssets().open("models/"+name);ByteArrayOutputStream out=new ByteArrayOutputStream()){
   byte[] b=new byte[8192];int n;while((n=in.read(b))!=-1)out.write(b,0,n);return out.toByteArray();
  }
 }
 @Test public void testRestorationInference()throws Exception{
  try(RestorationModel m=new RestorationModel(asset("realesr-general-x4v3.onnx"))){
   float[] rgb=new float[12288];java.util.Arrays.fill(rgb,.5f);float[][][][] y=m.infer(rgb);
   assertEquals(256,y[0][0].length);assertEquals(256,y[0][0][0].length);
   for(float[][] c:y[0])for(float[] row:c)for(float v:row)assertTrue(Float.isFinite(v));
  }
 }
 @Test public void testFaceInferenceRepeatability()throws Exception{
  byte[] data=asset("mobilefacenet.tflite");ByteBuffer model=ByteBuffer.allocateDirect(data.length).order(ByteOrder.nativeOrder());model.put(data).rewind();
  try(FaceEmbeddingModel m=new FaceEmbeddingModel(model,112,128)){
   ByteBuffer input=ByteBuffer.allocateDirect(3*112*112*4).order(ByteOrder.nativeOrder());for(int i=0;i<3*112*112;i++)input.putFloat((i%251)/250f);input.rewind();
   float[] x=m.infer(input),y=m.infer(input);double dot=0;for(int i=0;i<128;i++)dot+=x[i]*y[i];assertTrue(dot>.999);FaceGroups groups=new FaceGroups(128,.85);assertEquals(groups.add(x),groups.add(y));
  }
 }
}
""",encoding="utf-8")

replace(root/"app/build.gradle","dependencies {","dependencies {\n androidTestImplementation 'androidx.test:runner:1.7.0'\n androidTestImplementation 'junit:junit:4.13.2'\n")

# Keep user-visible strings in resources and remove obsolete heading.
strings_path=res/"values/sb_strings.xml"
tree=ET.parse(strings_path)
for node in list(tree.getroot()):
    if node.get("name")=="viewer_heading":
        tree.getroot().remove(node)
for key,value in [("sb_ai_progress","%1$d / %2$d"),("sb_ai_saved_hint","Yüzler inceleniyor… Kayıtlı gruplar için dokunun.")]:
    ET.SubElement(tree.getroot(),"string",{"name":key}).text=value
tree.write(strings_path,encoding="utf-8",xml_declaration=True)

# Turkish count resource uses Android quantity selection.
tree=ET.parse(strings_path)
for node in list(tree.getroot()):
    if node.get("name")=="sb_selection_count":
        tree.getroot().remove(node)
plural=ET.SubElement(tree.getroot(),"plurals",{"name":"sb_selection_count"})
for quantity in ("one","other"):
    ET.SubElement(plural,"item",{"quantity":quantity}).text="%1$d seçili · %2$s"
tree.write(strings_path,encoding="utf-8",xml_declaration=True)
replace(m,"getString(R.string.sb_selection_count,n,size(bytes))","getResources().getQuantityString(R.plurals.sb_selection_count,n,n,size(bytes))")
# Exercise repeated real inference, record elapsed time without hardware-specific claims.
p=testdir/"AiRuntimeTest.java"
replace(p," @Test public void testFaceInferenceRepeatability()", """ @Test public void testRestorationRepeatedInference()throws Exception{
  try(RestorationModel m=new RestorationModel(asset("realesr-general-x4v3.onnx"))){
   float[] rgb=new float[12288];long start=android.os.SystemClock.elapsedRealtime();
   for(int i=0;i<8;i++){java.util.Arrays.fill(rgb,i/8f);float[][][][] y=m.infer(rgb);assertEquals(256,y[0][0].length);assertTrue(Float.isFinite(y[0][128][128]));}
   android.util.Log.i("SBPerformance","8 restoration tiles ms="+(android.os.SystemClock.elapsedRealtime()-start));
  }
 }
 @Test public void testFaceInferenceRepeatability()""".replace("y[0][128][128]","y[0][0][128][128]"))

# The same resolution-independent vector assets remain available at all densities.
# Raster launcher artwork is density-independent fallback; Android scales it as needed.
fallback=res/"drawable-nodpi"
fallback.mkdir(exist_ok=True)
(fallback/"ic_launcher.webp").write_bytes(logo_bytes)
(logo_dir/"ic_launcher.webp").unlink()

# Android 15 target: opt out of enforced edge-to-edge temporarily while retaining
# existing dialog and gallery layout; Android 16 migration requires inset testing.
gradle_path=root/"app/build.gradle"
import re
gradle_text=gradle_path.read_text(encoding="utf-8")
gradle_text,n=re.subn(r"\btargetSdk(?:Version)?\s+\d+","targetSdk 35",gradle_text)
assert n==1,"target SDK declaration"
gradle_path.write_text(gradle_text,encoding="utf-8")
# API 35-only style overrides; preserve original styles on API 30–34.
qualified=res/"values-v35"
qualified.mkdir(exist_ok=True)
for style_path in (res/"values").glob("*.xml"):
    st=ET.parse(style_path)
    styles=st.getroot().findall("style")
    if not styles: continue
    out=ET.Element("resources")
    for style in styles:
        ET.SubElement(style,"item",{"name":"android:windowOptOutEdgeToEdgeEnforcement"}).text="true"
        out.append(style)
    target=qualified/style_path.name
    assert not target.exists(),"existing qualified styles require merge"
    ET.ElementTree(out).write(target,encoding="utf-8",xml_declaration=True)
# Keep confirmed single tap behavior; expose explicit accessible click action.
viewer=v.read_text(encoding="utf-8")
start=viewer.index("class ZoomImage")
end=viewer.index("ZoomImage(){",start)
viewer=viewer[:end]+"""@Override public boolean performAccessibilityAction(int action,android.os.Bundle args){
   if(action==android.view.accessibility.AccessibilityNodeInfo.ACTION_CLICK){performClick();return true;}
   return super.performAccessibilityAction(action,args);
  }
  """+viewer[end:]
v.write_text(viewer,encoding="utf-8")

# Generate actual density-specific launcher artwork using the original embedded image.
from PIL import Image
from io import BytesIO
with Image.open(BytesIO(logo_bytes)) as logo:
    for density,px in (("mdpi",48),("hdpi",72),("xhdpi",96),("xxhdpi",144),("xxxhdpi",192)):
        folder=res/("drawable-"+density)
        folder.mkdir(exist_ok=True)
        logo.resize((px,px),Image.Resampling.LANCZOS).save(folder/"ic_launcher.webp",format="WEBP",lossless=True)
(fallback/"ic_launcher.webp").unlink()
# Route confirmed taps through the touch handler, including delayed confirmation.
viewer=v.read_text(encoding="utf-8")
start=viewer.index("class ZoomImage")
prefix=viewer[:start]
zoom=viewer[start:]
old="@Override public boolean onSingleTapConfirmed(MotionEvent e){performClick();return true;}"
assert old in zoom
zoom=zoom.replace(old,"@Override public boolean onSingleTapConfirmed(MotionEvent e){confirmedTap=true;MotionEvent click=MotionEvent.obtain(e);try{onTouchEvent(click);}finally{click.recycle();}return true;}",1)
import re
zoom,n=re.subn(r"(public boolean onTouchEvent\(MotionEvent \w+\)\s*\{)",r"\1 if(confirmedTap){confirmedTap=false;performClick();return true;}",zoom,count=1)
assert n==1
zoom=zoom.replace("ZoomImage(){","private boolean confirmedTap;\n  ZoomImage(){",1)
v.write_text(prefix+zoom,encoding="utf-8")

# Exercise actual gallery launch on every emulator, not only isolated model inference.
(testdir/"GalleryLaunchTest.java").write_text("""package com.mihenk.galeri;
import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import androidx.test.platform.app.InstrumentationRegistry;
import org.junit.Test;
import static org.junit.Assert.*;
public class GalleryLaunchTest {
 @Test public void launchGallery() {
  Instrumentation inst=InstrumentationRegistry.getInstrumentation();
  Intent intent=inst.getTargetContext().getPackageManager().getLaunchIntentForPackage(inst.getTargetContext().getPackageName());
  assertNotNull(intent);
  intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
  Activity activity=inst.startActivitySync(intent);
  try {
   inst.waitForIdleSync();
   inst.runOnMainSync(()->{
    assertFalse(activity.isFinishing());
    assertNotNull(activity.findViewById(android.R.id.content));
    assertTrue(activity.getWindow().getDecorView().getWidth()>0);
   });
  } finally {inst.runOnMainSync(activity::finish);}
 }
}
""",encoding="utf-8")

# Target API 36 and protect activity content from enforced edge-to-edge.
gradle_text=gradle_path.read_text(encoding="utf-8")
gradle_text,n=re.subn(r"\bcompileSdk(?:Version)?\s+\d+","compileSdk 36",gradle_text)
assert n==1
gradle_text=gradle_text.replace("targetSdk 35","targetSdk 36")
gradle_path.write_text(gradle_text,encoding="utf-8")
activity=m.read_text(encoding="utf-8")
# Install on the stable android content container after Activity creation.
pattern=r"(super\.onCreate\([^;]*\);)"
activity,n=re.subn(pattern,r"\1 if(android.os.Build.VERSION.SDK_INT>=35){getWindow().getDecorView().post(()->{android.view.View content=findViewById(android.R.id.content);if(content!=null){content.setOnApplyWindowInsetsListener((view,insets)->{android.graphics.Insets bars=insets.getInsets(android.view.WindowInsets.Type.systemBars()|android.view.WindowInsets.Type.displayCutout());view.setPadding(bars.left,bars.top,bars.right,bars.bottom);return insets;});content.requestApplyInsets();}});}",activity,count=1)
assert n==1,"activity creation hook"
m.write_text(activity,encoding="utf-8")

# Verify the actual content inset contract on Android 16 after launch.
p=testdir/"GalleryLaunchTest.java"
replace(p,"assertTrue(activity.getWindow().getDecorView().getWidth()>0);","""assertTrue(activity.getWindow().getDecorView().getWidth()>0);
    if(android.os.Build.VERSION.SDK_INT>=36 && activity.getApplicationInfo().targetSdkVersion>=36){
     android.view.View content=activity.findViewById(android.R.id.content);
     android.view.WindowInsets insets=content.getRootWindowInsets();
     assertNotNull(insets);
     android.graphics.Insets bars=insets.getInsets(android.view.WindowInsets.Type.systemBars()|android.view.WindowInsets.Type.displayCutout());
     assertTrue(content.getPaddingTop()>=bars.top);
     assertTrue(content.getPaddingBottom()>=bars.bottom);
    }""")

# Batch cache pruning: bound overshoot to 255 entries per open cache instance.
p=src/"LabelIndex.java"
replace(p," LabelIndex(Context c)"," private int writes;\n LabelIndex(Context c)")
replace(p,'   db.execSQL("DELETE FROM labels WHERE rowid IN (SELECT rowid FROM labels ORDER BY rowid DESC LIMIT -1 OFFSET 100000)");','   if((writes++ & 255)==0)db.execSQL("DELETE FROM labels WHERE rowid IN (SELECT rowid FROM labels ORDER BY rowid DESC LIMIT -1 OFFSET 100000)");')
# Validate model response to distinct image inputs, not just repeatability.
p=testdir/"AiRuntimeTest.java"
replace(p," @Test public void testRestorationRepeatedInference()", """ @Test public void testRestorationRespondsToInput()throws Exception{
  try(RestorationModel model=new RestorationModel(asset("realesr-general-x4v3.onnx"))){
   float[] rgb=new float[12288];float[][][][] dark=model.infer(rgb);
   java.util.Arrays.fill(rgb,1f);float[][][][] bright=model.infer(rgb);
   assertTrue(bright[0][0][128][128]-dark[0][0][128][128]>.25f);
  }
 }
 @Test public void testRestorationRepeatedInference()""")

# UI redesign source inspection and first native palette (Obsidian dark).
replace(src/"Palette.java","0xff0f1115,0xff171a20,0xfff3f4f6,0xffa7afbc,0xffc6a669,0xffffb4a9,0xff17130b,0xff30343b,0xff4a3d27","0xff000000,0xff131315,0xfff2f2f0,0xff85858a,0xffc9ced6,0xffd6534b,0xff000000,0xff242427,0xff36383d")
replace(m,"Gece · şampanya","Obsidian · koyu")

# Preserve existing theme IDs; add six premium variants alongside legacy themes.
p=src/"Palette.java"
replace(p," static Palette of(int n){switch(n){", """ static boolean light(int n){return n==2||n==3||n>=6&&n<=8;}
 static Palette of(int n){switch(n){
 case 4:return new Palette(0xff1a1713,0xff26221c,0xfff3ede0,0xffa99f8d,0xffc9a877,0xffffb4a9,0xff1a1713,0xff332e26,0xff493e2e);
 case 5:return new Palette(0xff0f1114,0xff1b1e23,0xffe6e9ed,0xff8b929c,0xffa0b6ce,0xffffb4a9,0xff0f1114,0xff262a31,0xff344354);
 case 6:return new Palette(0xfff5f5f6,0xffe8e8ea,0xff0b0b0c,0xff626267,0xff3a4150,0xffa52c25,0xffffffff,0xffdadadd,0xffd2d5db);
 case 7:return new Palette(0xfffaf7f0,0xffefe9dc,0xff2a2722,0xff6e6658,0xff795d3b,0xffa52c25,0xffffffff,0xffe4ddcd,0xffe5d6bd);
 case 8:return new Palette(0xffe9ecef,0xffdadee3,0xff14171b,0xff515a65,0xff40566e,0xffa52c25,0xffffffff,0xffcdd2d8,0xffc5d0dc);""")
replace(m,'Math.min(3,prefs.getInt("theme",0))','Math.min(8,prefs.getInt("theme",0))')
replace(m,'themeId==2?R.style.AppThemeLight:themeId==3?R.style.AppThemeWarm:themeId==1?R.style.AppThemeForest:R.style.AppTheme','themeId==3?R.style.AppThemeWarm:Palette.light(themeId)?R.style.AppThemeLight:themeId==1?R.style.AppThemeForest:R.style.AppTheme')
for path in (m,v):
    t=path.read_text().replace("a.themeId>=2","Palette.light(a.themeId)").replace("themeId>=2","Palette.light(themeId)")
    path.write_text(t)
replace(m,'"Kum · sıcak bej ve bakır"};','"Kum · sıcak bej ve bakır","Ivory · koyu","Titanium · koyu","Obsidian · açık","Ivory · açık","Titanium · açık"};')
replace(m,'item.setBackground(bg(tab==i?SELECT:BG,16))','item.setBackground(bg(tab==i?SELECT:BG,themeId==4||themeId==7?8:themeId==5||themeId==8?3:24))')
replace(root/"app/build.gradle","versionCode 57; versionName '12.4.28'","versionCode 58; versionName '12.5.0'")
(testdir/"PremiumThemeTest.java").write_text("""package com.mihenk.galeri;
import org.junit.Test;
import static org.junit.Assert.*;
public class PremiumThemeTest {
 @Test public void allThemesHaveReadableText(){
  for(int n=0;n<9;n++){
   Palette p=Palette.of(n);
   assertTrue("ink "+n,Palette.contrast(p.ink,p.bg)>=4.5);
   assertTrue("accent "+n,Palette.contrast(p.accent,p.onAccent)>=4.5);
   assertEquals(n==2||n==3||n>=6,Palette.light(n));
  }
 }
}
""")
