#!/usr/bin/env python3
"""Non-destructive Android UI smoke tests on an empty, disposable emulator."""
import pathlib, re, subprocess, time, xml.etree.ElementTree as ET
import hashlib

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
def normalize_button(s):
    # Android uppercases dialog buttons according to the emulator locale.
    # English and Turkish casing of I/İ/ı must identify the same button.
    return s.casefold().replace("\u0307","").replace("ı","i")
def find(label, timeout=45):
    return wait_node(lambda n: label in (n.get("text"),n.get("content-desc")) or (n.get("class")=="android.widget.Button" and normalize_button(n.get("text") or "")==normalize_button(label)),label,timeout)
def nav(label, heading):
    node=wait_node(lambda n:n.get("content-desc")==label and n.get("clickable")=="true",label)
    tap_node(node)
    find(heading)
def tap_node(node):
    a,b,c,d=map(int,re.findall(r"\d+",node.attrib["bounds"]))
    shell("input","tap",str((a+c)//2),str((b+d)//2))
    time.sleep(1)
def ready():
    if "12.3." in apks[0].name:
        wait_node(lambda n:(n.get("text") or "").startswith("Fotoğraf: ") or n.get("content-desc") in {"Temizlik merkezi","Tarih onarım merkezi","Koleksiyonlar"},"archive loaded",90)
    else:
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
def system_confirmation():
    # Android MediaProvider owns the confirmation, not the gallery.
    allowed={"com.android.providers.media.module","com.google.android.providers.media.module","com.android.providers.media","com.android.permissioncontroller","com.google.android.permissioncontroller"}
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        for n in ui().iter("node"):
            if n.get("package") not in allowed: continue
            rid=n.get("resource-id","")
            label=(n.get("text") or "").casefold()
            if rid.endswith(":id/button1") or (n.get("class")=="android.widget.Button" and label in {"allow","move to trash","restore","move","delete","ok"}):
                tap_node(n)
                return
        time.sleep(1)
    raise AssertionError("Android media confirmation not found; no automatic fallback")
def verify_originals(base,names,expected):
    for name in names:
        actual=subprocess.check_output(["adb","exec-out","cat",base+"/"+name])
        assert hashlib.sha256(actual).hexdigest()==expected,"Original content changed: "+name
def select_all_visible():
    click("Seç")
    wait_node(lambda n:(n.get("text") or "").startswith("0 seçili") or (n.get("text") or "")=="Görünenlerin tümünü seç (normal arşivde favoriler hariç)","selection toolbar or legacy dialog")
    tree=ui()
    legacy="Görünenlerin tümünü seç (normal arşivde favoriler hariç)"
    if any(n.get("text")==legacy for n in tree.iter("node")):
        click(legacy)
    elif any(n.get("content-desc")=="Görünen fotoğrafların tümünü seç" for n in tree.iter("node")):
        click("Görünen fotoğrafların tümünü seç")
    else:
        # 12.1/12.2 originally had two Tümü controls: filter at top, action at bottom.
        nodes=[n for n in tree.iter("node") if n.get("package")==pkg and n.get("text")=="Tümü" and n.get("clickable")=="true"]
        if not nodes: raise AssertionError("Select-all action not found")
        tap_node(max(nodes,key=lambda n:int(re.findall(r"\d+",n.attrib["bounds"])[1])))
    wait_node(lambda n: re.match(r"^[1-9]\d* seçili",n.get("text") or "") is not None,"nonempty selection")
def compact_layout(names):
    # Check real UI geometry, not merely that the new APK installs.
    def nodes():
        return [n for n in ui().iter("node") if n.get("package")==pkg]
    def bounds(n):
        return tuple(map(int,re.findall(r"\d+",n.attrib["bounds"])))
    def assert_clean():
        tree=nodes()
        assert not any(n.get("class")=="android.widget.EditText" for n in tree),"Search field visible without request"
        assert not any("S B   G A L E R İ" in (n.get("text") or "") for n in tree),"Redundant app name visible"
        assert not any((n.get("text") or "").startswith("Çekim tarihlerini doğrulamak") for n in tree),"Persistent help text visible"
        assert not any(n.get("class")=="android.widget.HorizontalScrollView" for n in tree),"Persistent filter strip visible"
    assert_clean()
    first=wait_node(lambda n:any(name in (n.get("content-desc") or "") for name in names),"first photo")
    height=max(bounds(n)[3] for n in nodes())
    fraction=bounds(first)[1]/height
    print(f"LAYOUT: first photo begins at {fraction:.1%} of content height",flush=True)
    assert fraction<.25,"Gallery header takes more than a quarter of the screen"
    snapshot("compact-library")
    click("Ara")
    wait_node(lambda n:n.get("class")=="android.widget.EditText","on-demand search field")
    snapshot("compact-search")
    click("Ara") if any(n.get("content-desc")=="Ara" for n in nodes()) else shell("input","keyevent","4")
    # IME may consume the first back event; close search through the toolbar.
    if any(n.get("class")=="android.widget.EditText" for n in nodes()):
        tap_node(wait_node(lambda n:n.get("content-desc")=="Ara" and n.get("clickable")=="true","close search"))
    assert_clean()
    click("Filtre")
    find("Fotoğrafları filtrele")
    snapshot("compact-filter")
    click("KAPAT")
    assert_clean()
    print("PASS: compact photo-first layout; search and filters only open on demand",flush=True)

def selection_gestures(names):
    # Only run this on a version containing the range selection implementation.
    def center(n):
        x1,y1,x2,y2=map(int,re.findall(r"\d+",n.attrib["bounds"]))
        return (x1+x2)//2,(y1+y2)//2
    def photo(name):
        return wait_node(lambda n:name in (n.get("content-desc") or "") and n.get("class")!="android.widget.GridView",name)
    click("Seç")
    wait_node(lambda n:(n.get("text") or "").startswith("0 seçili"),"empty selection mode")
    tap_node(photo(names[0]))
    wait_node(lambda n:(n.get("text") or "").startswith("1 seçili"),"single selection")
    tap_node(photo(names[0]))
    wait_node(lambda n:(n.get("text") or "").startswith("0 seçili"),"deselect retains selection mode")
    a=center(photo(names[0]));b=center(photo(names[1]))
    assert abs(a[1]-b[1])<abs(a[0]-b[0]),"Fixture photos must share a row"
    shell("input","swipe",str(a[0]),str(a[1]),str(b[0]),str(b[1]),"600")
    wait_node(lambda n:(n.get("text") or "").startswith("2 seçili"),"two selected by drag")
    snapshot("range-selection")
    shell("input","keyevent","4")
    find("Seç")
    print("PASS: drag selects both photos; back exits selection without modifying files",flush=True)
def safe_trash_restore(base,names,expected):
    nav("Temizlik","Temizlik merkezi")
    click("Akıllı tarama")
    wait_node(lambda n:(n.get("text") or "").startswith("Tarama tamamlandı"),"scan completed",120)
    click("Birebir kopyalar")
    click("Tüm gruplar (1)")
    find("Fotoğraf: 2")
    select_all_visible()
    click("Çöpe taşı")
    find("Çöp kutusuna taşı")
    wait_node(lambda n:"1 son kopya korundu." in (n.get("text") or ""),"last duplicate protected in confirmation")
    click("VAZGEÇ")
    verify_originals(base,names,expected)
    print("PASS: cancelled trash request leaves both originals unchanged",flush=True)
    click("Çöpe taşı")
    click("DEVAM")
    system_confirmation()
    ready()
    nav("Fotoğraflar","Fotoğraf: 1")
    snapshot("one-copy-retained")
    nav("Temizlik","Temizlik merkezi")
    # The trash entry is below the fold on smaller displays.
    for attempt in range(8):
        matches=[n for n in ui().iter("node") if n.get("package")==pkg and n.get("text")=="Çöp kutusu"]
        if matches:
            tap_node(matches[0]); break
        size=shell("wm","size")
        w,h=map(int,re.findall(r"(\d+)x(\d+)",size)[-1])
        shell("input","swipe",str(w//2),str(int(h*.76)),str(w//2),str(int(h*.35)),"450")
        time.sleep(1)
    else:
        raise AssertionError("Trash entry not found after scrolling")
    find("Fotoğraf: 1")
    snapshot("trash")
    select_all_visible()
    click("Geri al")
    find("Çöp kutusundan geri al")
    click("DEVAM")
    system_confirmation()
    find("Fotoğraf: 0")
    nav("Fotoğraflar","Fotoğraf: 2")
    verify_originals(base,names,expected)
    snapshot("restored")
    print("PASS: last copy protected, system-approved trash and restoration, both original hashes preserved",flush=True)
def auto_exif_test(base):
    # Seed a genuine JPEG only after the original duplicate/trash tests.
    nav("Tarih","Tarih onarım merkezi")
    click("Otomatik tarih kontrolü")
    click("ETKİNLEŞTİR")
    wait_node(lambda n:(n.get("text") or "").strip().startswith("Açık"),"automatic EXIF indexing enabled",120)
    result=adb("shell","am","instrument","-w","-r","-e","mode","exif","com.sbgaleri.fixture/.SeedMedia",timeout=120)
    print(result,flush=True)
    match=re.search(r"fixture_sha256=([0-9a-f]{64})",result)
    if not match or "INSTRUMENTATION_CODE: -1" not in result:
        raise AssertionError("Conflicting EXIF fixture could not be published")
    shell("am","force-stop",pkg)
    launch()
    nav("Fotoğraflar","Fotoğraf: 3")
    wait_node(lambda n:"SBEXIF_20241020.jpg" in (n.get("content-desc") or "") and "19.04.2012" in (n.get("content-desc") or ""),"EXIF date takes precedence over 2024 filename",120)
    verify_originals(base,["SBEXIF_20241020.jpg"],match.group(1))
    snapshot("automatic-exif")
    print("PASS: automatic EXIF indexing on new archive entry, 2012 original date over 2024 filename, original bytes preserved",flush=True)
def face_detection_test(base):
    result=adb("shell","am","instrument","-w","-r","-e","mode","face","com.sbgaleri.fixture/.SeedMedia",timeout=120)
    print(result,flush=True)
    match=re.search(r"fixture_sha256=([0-9a-f]{64})",result)
    assert match and "INSTRUMENTATION_CODE: -1" in result,"Face fixture publication failed"
    shell("am","force-stop",pkg)
    launch()
    nav("Fotoğraflar","Fotoğraf: 4")
    shell("svc","wifi","disable")
    shell("svc","data","disable")
    try:
        nav("Temizlik","Temizlik merkezi")
        for attempt in range(10):
            matches=[n for n in ui().iter("node") if n.get("package")==pkg and n.get("text")=="Yüz algılama"]
            if matches:
                tap_node(matches[0]);break
            w,h=map(int,re.findall(r"(\d+)x(\d+)",shell("wm","size"))[-1])
            shell("input","swipe",str(w//2),str(int(h*.78)),str(w//2),str(int(h*.30)),"450")
        else: raise AssertionError("Face scan entry missing")
        click("TARA")
        find("1 fotoğrafta yüz bulundu. 0 hata.",180)
        find("SBFACE_NASA.png")
        snapshot("offline-face-detection")
        click("KAPAT")
        verify_originals(base,["SBFACE_NASA.png"],match.group(1))
        print("PASS: bundled face detector offline; one real face image and three negative controls; original preserved",flush=True)
    finally:
        shell("svc","wifi","enable")
        shell("svc","data","enable")

def fixture():
    print(adb("install","fixture.apk",timeout=180),flush=True)
    result=adb("shell","am","instrument","-w","-r","com.sbgaleri.fixture/.SeedMedia",timeout=120)
    print(result,flush=True)
    match=re.search(r"fixture_sha256=([0-9a-f]{64})",result)
    if not match or "INSTRUMENTATION_CODE: -1" not in result:
        raise AssertionError("Native fixture instrumentation failed")
    return "/sdcard/Pictures/SB-Smoke",["SBTEST_20170815_A.png","SBTEST_COPY.png"],match.group(1)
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
    wait_node(lambda n: names[0] in (n.get("content-desc") or "") and "15.08.2017" in (n.get("content-desc") or ""),"2017 filename date")
    snapshot("initial")
    if "12.3." in apks[0].name:
        compact_layout(names)
    if any(v in apks[0].name for v in ("12.2.","12.3.")):
        selection_gestures(names)
        verify_originals(base,names,expected)
    for label,heading in [("Albümler","Koleksiyonlar"),("Temizlik","Temizlik merkezi"),("Tarih","Tarih onarım merkezi"),("Fotoğraflar","Fotoğraf: 2")]:
        nav(label,heading)
        if "12.3." in apks[0].name:
            snapshot("screen-"+str(["Albümler","Temizlik","Tarih","Fotoğraflar"].index(label)))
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
    night_label="Gece · şampanya" if any(v in apks[0].name for v in ("12.2.","12.3.")) else "Gece · grafit ve turkuaz"
    for label,name in [("Orman · koyu yeşil ve adaçayı","forest"),("Porselen · açık ve petrol mavisi","porcelain"),("Kum · sıcak bej ve bakır","sand"),(night_label,"night")]:
        click("Görünüm ve tema")
        click(label)
        click("UYGULA")
        find("Görünüm ve tema")
        ready()
        click("Görünüm ve tema")
        selected=find(label)
        assert selected.get("checked")=="true", "Theme not saved: "+label
        shell("input","keyevent","4")
        snapshot(name)
        print("PASS: persisted theme "+name,flush=True)
    shell("am","force-stop",pkg)
    launch()
    safe_trash_restore(base,names,expected)
    auto_exif_test(base)
    # Filename is a packaging detail, not the installed application version.
    installed=shell("dumpsys","package",pkg)
    version=re.search(r"\bversionName=([0-9]+\.[0-9]+\.[0-9]+)",installed)
    if not version: raise AssertionError("Cannot establish installed APK version")
    actual_version=tuple(map(int,version.group(1).split(".")))
    print("Installed version:",version.group(1),flush=True)
    if actual_version >= (12,4,0):
        face_detection_test(base)
    else:
        raise AssertionError("Face verification requires version 12.4.0 or newer")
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
