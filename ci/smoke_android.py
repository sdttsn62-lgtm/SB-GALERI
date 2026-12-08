#!/usr/bin/env python3
"""Non-destructive Android UI smoke tests on an empty, disposable emulator."""
import pathlib, re, subprocess, time, xml.etree.ElementTree as ET
import hashlib, struct, zlib, shlex

pkg="com.mihenk.galeri"
out=pathlib.Path("smoke-output")
out.mkdir(exist_ok=True)
def adb(*args, timeout=60):
    return subprocess.check_output(["adb",*args],text=True,stderr=subprocess.STDOUT,timeout=timeout)
def shell(*args):
    return adb("shell",*args)
def ui():
    shell("uiautomator","dump","/sdcard/sb-ui.xml")
    return ET.fromstring(shell("cat","/sdcard/sb-ui.xml"))
def wait_node(predicate, label, timeout=45):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        try:
            for node in ui().iter("node"):
                if node.get("package")==pkg and predicate(node):
                    return node
        except (subprocess.SubprocessError, ET.ParseError):
            pass
        time.sleep(1)
    try:
        tree=ui()
        visible=[(n.get("text"), n.get("content-desc"), n.get("package")) for n in tree.iter("node") if n.get("text") or n.get("content-desc")]
        print("Visible elements at timeout:",visible,flush=True)
    except Exception as e:
        print("Unable to collect UI:",e,flush=True)
    raise AssertionError("UI element not found: "+label)
def find(label, timeout=45):
    return wait_node(lambda n: label in (n.get("text"),n.get("content-desc")),label,timeout)
def nav(label, heading):
    node=wait_node(lambda n:n.get("content-desc")==label and n.get("clickable")=="true",label)
    tap_node(node)
    find(heading)
def tap_node(node):
    a,b,c,d=map(int,re.findall(r"\d+",node.attrib["bounds"]))
    shell("input","tap",str((a+c)//2),str((b+d)//2))
    time.sleep(1)
def ready():
    find("Çekim tarihlerini doğrulamak için Tarih sekmesini aç.",90)
def click(label):
    tap_node(find(label))
def launch():
    result=shell("am","start","-W","-n",pkg+"/.MainActivity")
    if "Error:" in result or "Status: ok" not in result:
        raise AssertionError(result)
    find("Görünüm ve tema")
    ready()
def snapshot(name):
    (out/(name+".xml")).write_text(ET.tostring(ui(),encoding="unicode"),encoding="utf-8")
    (out/(name+".png")).write_bytes(subprocess.check_output(["adb","exec-out","screencap","-p"]))
def fixture():
    # Generate two byte-identical PNGs, without external packages or personal media.
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    w=h=96
    raw=b"".join(b"\x00"+bytes((x*2+y*3)%256 for x in range(w*3)) for y in range(h))
    data=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")
    names=["SBTEST_20170815_A.png","SBTEST_COPY.png"]
    base="/sdcard/Pictures/SB-Smoke"
    shell("mkdir","-p",base)
    for name in names:
        p=out/name
        p.write_bytes(data)
        # Publish fixtures through the same MediaStore API used by ordinary apps.
        collection="content://media/external_primary/images/media"
        inserted=shell("content","insert","--uri",collection,"--bind","_display_name:s:"+name,"--bind","mime_type:s:image/png","--bind","relative_path:s:Pictures/SB-Smoke/","--bind","is_pending:i:1")
        print("Fixture insert:",inserted,flush=True)
        match=re.search(r"content://[^\s]+/\d+",inserted)
        if not match:
            # Some Android content clients do not print the insert URI.
            result=shell("content","query","--uri",collection,"--projection","_id:_display_name","--where",shlex.quote("_display_name='"+name+"'"))
            match_id=re.search(r"_id=(\d+)",result)
            if not match_id: raise AssertionError("Fixture insert ID unavailable: "+result)
            uri=collection+"/"+match_id.group(1)
        else:
            uri=match.group(0)
        subprocess.run(["adb","shell","-T","content","write","--uri",uri],input=data,check=True,timeout=60)
        print("Fixture publish:",shell("content","update","--uri",uri,"--bind","is_pending:i:0"),flush=True)
        row=shell("content","query","--uri",uri,"--projection","_display_name:mime_type:_size:is_pending:is_trashed")
        print("Published fixture:",row,flush=True)
        if "is_pending=0" not in row or name not in row: raise AssertionError("Fixture not published: "+row)
    expected=hashlib.sha256(data).hexdigest()
    # The gallery only opens after MediaStore has indexed both fixtures.
    until=time.monotonic()+60
    while time.monotonic()<until:
        rows=shell("content","query","--uri","content://media/external/images/media","--projection","_display_name")
        if all(name in rows for name in names): break
        time.sleep(2)
    else: raise AssertionError("Fixtures not indexed in MediaStore")
    return base,names,expected
try:
    apks=list(pathlib.Path("apk").glob("*.apk"))
    if len(apks)!=1: raise AssertionError("Exactly one APK expected")
    print(adb("install","-g",str(apks[0]),timeout=180))
    sdk=int(shell("getprop","ro.build.version.sdk").strip())
    perms=["android.permission.READ_MEDIA_IMAGES","android.permission.READ_MEDIA_VIDEO"] if sdk>=33 else ["android.permission.READ_EXTERNAL_STORAGE"]
    for perm in perms:
        shell("pm","grant",pkg,perm)
    print("App permissions:",shell("dumpsys","package",pkg).split("runtime permissions:")[-1][:2500],flush=True)
    adb("logcat","-c")
    shell("input","keyevent","82")
    base,names,expected=fixture()
    launch()
    # Query through the app's own UID to distinguish MediaStore visibility from UI loading.
    try:
        query=shell("run-as",pkg,"content","query","--uri","content://media/external/images/media","--projection","_display_name:mime_type:_size:width:height")
        print("MediaStore under app UID:",query,flush=True)
    except subprocess.SubprocessError as e:
        print("Optional app UID diagnostic unavailable:",e,flush=True)
    # Explicit refresh ensures the gallery reloads even if scanner callbacks arrive late.
    click("Diğer araçlar")
    click("Arşivi yenile")
    ready()
    wait_node(lambda n: names[0] in (n.get("content-desc") or "") and "15.08.2017" in (n.get("content-desc") or ""),"2017 filename date")
    snapshot("initial")
    for label,heading in [("Albümler","Koleksiyonlar"),("Temizlik","Temizlik merkezi"),("Tarih","Tarih onarım merkezi"),("Fotoğraflar","Fotoğraf: 2")]:
        nav(label,heading)
    nav("Temizlik","Temizlik merkezi")
    click("Akıllı tarama")
    wait_node(lambda n:(n.get("text") or "").startswith("Tarama tamamlandı"),"scan completed",120)
    click("Birebir kopyalar")
    click("Tüm gruplar (1)")
    find("Fotoğraf: 2")
    wait_node(lambda n:(n.get("text") or "").startswith("KORU · "),"one protected duplicate")
    wait_node(lambda n:(n.get("text") or "").startswith("AYNI · "),"one duplicate candidate")
    snapshot("duplicates")
    nav("Fotoğraflar","Fotoğraf: 2")
    for name in names:
        actual=subprocess.check_output(["adb","exec-out","cat",base+"/"+name])
        assert hashlib.sha256(actual).hexdigest()==expected, "Scan changed original file"
    print("PASS: old filename date, duplicate detection, original byte preservation")
    for label,name in [("Orman · koyu yeşil ve adaçayı","forest"),("Porselen · açık ve petrol mavisi","porcelain"),("Kum · sıcak bej ve bakır","sand"),("Gece · grafit ve turkuaz","night")]:
        click("Görünüm ve tema")
        click(label)
        click("Uygula")
        find("Görünüm ve tema")
        ready()
        click("Görünüm ve tema")
        selected=find(label)
        assert selected.get("checked")=="true", "Theme not saved: "+label
        shell("input","keyevent","4")
        snapshot(name)
    shell("am","force-stop",pkg)
    launch()
    crash=adb("logcat","-d","-b","crash")
    if re.search(r"Process:\s*"+re.escape(pkg)+r"\b",crash):
        raise AssertionError("Application crash found in logcat")
    print("PASS: install, launch, four tabs, four persisted themes, date recovery, duplicate scan, restart; no app crash.")
except Exception:
    try:
        snapshot("failure")
    except Exception as e:
        print("Unable to capture failure screen:",e,flush=True)
    try:
        print(adb("logcat","-d","-b","crash"),flush=True)
    except Exception:
        pass
    raise
finally:
    try: (out/"logcat.txt").write_text(adb("logcat","-d","-t","2000"),encoding="utf-8")
    except Exception: pass
