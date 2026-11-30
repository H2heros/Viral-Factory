#!/usr/bin/env python3
from pathlib import Path
import re
import shutil
import sys

root = Path(__file__).resolve().parents[1]
android = root / "android"
if not android.is_dir():
    raise SystemExit("Android project is missing; run npx cap add android first.")

source_root = root / "android-native" / "app" / "src" / "main" / "java"
target_root = android / "app" / "src" / "main" / "java"
for source in source_root.rglob("*.java"):
    relative = source.relative_to(source_root)
    target = target_root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

activities = list(target_root.rglob("MainActivity.java"))
if len(activities) != 1:
    raise SystemExit(f"Expected one generated MainActivity.java, found {len(activities)}")
activity = activities[0]
text = activity.read_text(encoding="utf-8")
if "ViralFactoryDevicePlugin" not in text:
    package = re.search(r"^package\s+([\w.]+);", text, re.MULTILINE)
    if not package:
        raise SystemExit("Could not determine generated MainActivity package.")
    plugin_package = "com.viralfactory.studio"
    text = text.replace(
        f"package {package.group(1)};",
        f"package {package.group(1)};\n\nimport {plugin_package}.ViralFactoryDevicePlugin;",
        1,
    )
    marker = "public class MainActivity extends BridgeActivity {"
    if marker not in text:
        raise SystemExit("Unexpected Capacitor MainActivity template; refusing a blind edit.")
    text = text.replace(
        marker,
        marker + "\n    @Override\n    public void onCreate(android.os.Bundle savedInstanceState) {\n"
        "        registerPlugin(ViralFactoryDevicePlugin.class);\n"
        "        super.onCreate(savedInstanceState);\n"
        "    }",
        1,
    )
    activity.write_text(text, encoding="utf-8")

print("Installed ViralFactoryDevice Capacitor plugin and registered it in MainActivity.")
