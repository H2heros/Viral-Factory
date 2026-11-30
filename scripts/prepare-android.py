#!/usr/bin/env python3
from pathlib import Path
import re
import shutil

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
source = activity.read_text(encoding="utf-8")
package_match = re.search(r"^package\s+([\w.]+);", source, re.MULTILINE)
if not package_match:
    raise SystemExit("Could not determine generated MainActivity package.")

plugin_package = "com.viralfactory.studio"
for plugin in ("ViralFactoryDevicePlugin", "ViralFactoryLocalPlugin"):
    import_line = f"import {plugin_package}.{plugin};"
    if import_line not in source:
        source = source.replace(
            f"package {package_match.group(1)};",
            f"package {package_match.group(1)};\n\n{import_line}",
            1,
        )

marker = "public class MainActivity extends BridgeActivity {"
if marker not in source:
    raise SystemExit("Unexpected Capacitor MainActivity template; refusing a blind edit.")
if "registerPlugin(ViralFactoryDevicePlugin.class)" not in source or "registerPlugin(ViralFactoryLocalPlugin.class)" not in source:
    if "void onCreate(" in source:
        raise SystemExit("MainActivity already defines onCreate; refusing to overwrite an unexpected lifecycle implementation.")
    source = source.replace(
        marker,
        marker + """
    @Override
    public void onCreate(android.os.Bundle savedInstanceState) {
        registerPlugin(ViralFactoryDevicePlugin.class);
        registerPlugin(ViralFactoryLocalPlugin.class);
        super.onCreate(savedInstanceState);
    }""",
        1,
    )
activity.write_text(source, encoding="utf-8")

engine = root / "artifacts" / "sd-cli-android-arm64-vulkan"
if not engine.is_file() or engine.stat().st_size == 0:
    raise SystemExit("Android Wan engine binary is missing. Build scripts/build-wan-android.sh before packaging the APK.")
jni_libs = android / "app" / "src" / "main" / "jniLibs" / "arm64-v8a"
jni_libs.mkdir(parents=True, exist_ok=True)
bundled_engine = jni_libs / "libsd-cli.so"
shutil.copy2(engine, bundled_engine)
bundled_engine.chmod(0o755)

print("Installed Viral Factory native plugins and packaged the Wan executable in Android nativeLibraryDir.")
