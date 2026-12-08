#!/usr/bin/env python3
"""Non-destructive Android UI smoke tests on an empty, disposable emulator."""
import os, pathlib, re, subprocess, time, xml.etree.ElementTree as ET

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
def find(label, timeout=30):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        tree=ui()
        for node in tree.iter("node"):
            if label in (node.get("text"),node.get("content-desc")) and node.get("package")==pkg:
                return node
        time.sleep(1)
    raise AssertionError("UI element not found: "+label)
def click(label):
    node=find(label)
    a,b,c,d=map(int,re.findall(r"\d+",node.attrib["bounds"]))
    shell("input","tap",str((a+c)//2),str((b+d)//2))
    time.sleep(1)
def launch():
    result=shell("am","start","-W","-n",pkg+"/.MainActivity")
    if "Error:" in result or "Status: ok" not in result:
        raise AssertionError(result)
    find("Görünüm ve tema")
def snapshot(name):
    (out/(name+".xml")).write_text(ET.tostring(ui(),encoding="unicode"),encoding="utf-8")
    (out/(name+".png")).write_bytes(subprocess.check_output(["adb","exec-out","screencap","-p"]))
try:
    apks=list(pathlib.Path("apk").glob("*.apk"))
    if len(apks)!=1: raise AssertionError("Exactly one APK expected")
    print(adb("install","-g",str(apks[0]),timeout=180))
    adb("logcat","-c")
    shell("input","keyevent","82")
    launch()
    snapshot("initial")
    for label in ["Albümler","Temizlik","Tarih","Fotoğraflar"]:
        click(label)
        find("Görünüm ve tema")
    for label,name in [("Orman · koyu yeşil ve adaçayı","forest"),("Porselen · açık ve petrol mavisi","porcelain"),("Kum · sıcak bej ve bakır","sand"),("Gece · grafit ve turkuaz","night")]:
        click("Görünüm ve tema")
        click(label)
        click("Uygula")
        find("Görünüm ve tema")
        snapshot(name)
    shell("am","force-stop",pkg)
    launch()
    crash=adb("logcat","-d","-b","crash")
    if re.search(r"Process:\s*"+re.escape(pkg)+r"\b",crash):
        raise AssertionError("Application crash found in logcat")
    print("PASS: install, launch, four tabs, four themes, restart; no app crash.")
finally:
    try: (out/"logcat.txt").write_text(adb("logcat","-d","-t","2000"),encoding="utf-8")
    except Exception: pass
