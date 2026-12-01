package com.viralfactory.studio;

import android.content.ContentValues;
import android.content.Context;
import android.app.ActivityManager;
import android.content.Intent;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.RandomAccessFile;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;

@CapacitorPlugin(name = "ViralFactoryLocal")
public class ViralFactoryLocalPlugin extends Plugin {
    private static final long MODEL_PACK_BYTES = 4725021654L;
    private static final String NEGATIVE = "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走";
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final AtomicBoolean downloading = new AtomicBoolean(false);
    private final AtomicBoolean generating = new AtomicBoolean(false);
    private volatile boolean cancelDownload = false;
    private volatile Process generationProcess;

    private void startGenerationForeground() {
        Intent intent = new Intent(getContext(), ViralFactoryGenerationService.class);
        if (Build.VERSION.SDK_INT >= 26) getContext().startForegroundService(intent);
        else getContext().startService(intent);
    }

    private void stopGenerationForeground() {
        getContext().stopService(new Intent(getContext(), ViralFactoryGenerationService.class));
    }

    private static final ModelFile[] MODELS = new ModelFile[] {
        new ModelFile("Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf", 816061024L,
            "82788a4a3ce6e206edd3e8e5fe512b2a75344a3d272d80f07cd4e48b60b7aaf7",
            "https://huggingface.co/off-grid-ai/Wan2.1-T2V-1.3B-GGUF/resolve/main/Wan2.1-T2V-1.3B-calibrated-Q4_K_S.gguf?download=true"),
        new ModelFile("umt5-xxl-encoder-Q4_K_M.gguf", 3655145312L,
            "17cf97a5bbbc60a646d6105b832b6f657ce904a8a1ad970e4b59df0c67584a40",
            "https://huggingface.co/off-grid-ai/Video-Companions-GGUF/resolve/main/umt5-xxl-encoder-Q4_K_M.gguf?download=true"),
        new ModelFile("wan_2.1_vae.safetensors", 253815318L,
            "2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b",
            "https://huggingface.co/off-grid-ai/Video-Companions-GGUF/resolve/main/wan_2.1_vae.safetensors?download=true")
    };

    private JSObject json(Object... pairs) {
        JSObject result = new JSObject();
        for (int i = 0; i + 1 < pairs.length; i += 2) result.put(String.valueOf(pairs[i]), pairs[i + 1]);
        return result;
    }

    private File modelDir() {
        File dir = new File(getContext().getFilesDir(), "wan-models");
        if (!dir.exists()) dir.mkdirs();
        return dir;
    }

    private File binaryFile() {
        return new File(getContext().getApplicationInfo().nativeLibraryDir, "libsd-cli.so");
    }

    private File outputFile() {
        return new File(getContext().getCacheDir(), "viral-factory-local.webm");
    }

    private File diagnosticsFile() {
        return new File(getContext().getCacheDir(), "viral-factory-engine.log");
    }

    private synchronized void logDiagnostic(String message) {
        try (FileOutputStream out = new FileOutputStream(diagnosticsFile(), true)) {
            String line = java.time.Instant.now().toString() + " " + message + "\n";
            out.write(line.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            out.flush();
        } catch (Exception ignored) { }
    }

    private String memorySnapshot() {
        ActivityManager manager = (ActivityManager) getContext().getSystemService(Context.ACTIVITY_SERVICE);
        ActivityManager.MemoryInfo info = new ActivityManager.MemoryInfo();
        if (manager != null) manager.getMemoryInfo(info);
        return "RAM available=" + (info.availMem / 1048576L) + " MiB"
            + ", lowMemory=" + info.lowMemory
            + ", appPss=" + (android.os.Debug.getPss()) + " KiB";
    }

    private String listVulkanDevices() throws Exception {
        Process process = new ProcessBuilder(binaryFile().getAbsolutePath(), "--list-devices")
            .directory(getContext().getFilesDir())
            .redirectErrorStream(true)
            .start();
        StringBuilder output = new StringBuilder();
        Thread reader = new Thread(() -> {
            try (BufferedReader in = new BufferedReader(new InputStreamReader(process.getInputStream()))) {
                String line;
                while ((line = in.readLine()) != null) {
                    synchronized (output) { output.append(line).append('\n'); }
                }
            } catch (Exception e) {
                synchronized (output) { output.append("[lecture liste périphériques] ").append(e.getMessage()).append('\n'); }
            }
        }, "ViralFactoryDeviceList");
        reader.start();
        if (!process.waitFor(20, TimeUnit.SECONDS)) {
            process.destroy();
            if (!process.waitFor(2, TimeUnit.SECONDS)) process.destroyForcibly();
            reader.join(2000);
            throw new Exception("Le diagnostic du moteur (--list-devices) dépasse 20 secondes. " + output);
        }
        reader.join(3000);
        int code = process.exitValue();
        String result;
        synchronized (output) { result = output.toString(); }
        logDiagnostic("LIST-DEVICES exit=" + code + "\n" + result);
        if (code != 0) throw new Exception("Le moteur ne parvient pas à énumérer ses périphériques (code " + code + "). " + result);
        if (!result.toLowerCase(Locale.ROOT).contains("vulkan")) {
            throw new Exception("Aucun périphérique Vulkan n'est exposé au moteur sur ce téléphone. Le rendu GPU est arrêté avant de bloquer Android. Périphériques détectés : " + result);
        }
        return result;
    }

    private boolean hasUnmeteredNetwork() {
        ConnectivityManager cm = (ConnectivityManager) getContext().getSystemService(Context.CONNECTIVITY_SERVICE);
        if (cm == null) return false;
        Network network = cm.getActiveNetwork();
        if (network == null) return false;
        NetworkCapabilities caps = cm.getNetworkCapabilities(network);
        return caps != null && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
            && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED);
    }

    private String sha256(File file) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (InputStream in = new BufferedInputStream(new FileInputStream(file))) {
            byte[] buffer = new byte[1024 * 1024];
            int read;
            while ((read = in.read(buffer)) != -1) digest.update(buffer, 0, read);
        }
        StringBuilder out = new StringBuilder();
        for (byte b : digest.digest()) out.append(String.format("%02x", b));
        return out.toString();
    }

    private File verificationMarker(ModelFile model) {
        return new File(modelDir(), model.name + ".verified");
    }

    private void writeVerificationMarker(File file, ModelFile model) throws Exception {
        String marker = model.bytes + ":" + file.lastModified() + ":" + model.sha;
        try (OutputStream out = new FileOutputStream(verificationMarker(model))) {
            out.write(marker.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            out.flush();
        }
    }

    private boolean modelMarkerValid(ModelFile model) {
        File file = new File(modelDir(), model.name);
        File marker = verificationMarker(model);
        if (!file.isFile() || file.length() != model.bytes || !marker.isFile()) return false;
        String expected = model.bytes + ":" + file.lastModified() + ":" + model.sha;
        try (InputStream in = new FileInputStream(marker)) {
            byte[] bytes = new byte[(int) marker.length()];
            int offset = 0;
            while (offset < bytes.length) {
                int n = in.read(bytes, offset, bytes.length - offset);
                if (n < 0) break;
                offset += n;
            }
            return expected.equals(new String(bytes, java.nio.charset.StandardCharsets.UTF_8));
        } catch (Exception e) {
            return false;
        }
    }

    private boolean modelValid(ModelFile model) {
        File file = new File(modelDir(), model.name);
        if (!file.isFile() || file.length() != model.bytes) return false;
        if (modelMarkerValid(model)) return true;
        try {
            if (!model.sha.equals(sha256(file))) return false;
            writeVerificationMarker(file, model);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    private boolean allModelsMarkedValid() {
        for (ModelFile model : MODELS) if (!modelMarkerValid(model)) return false;
        return true;
    }

    private boolean modelFilesPresent() {
        for (ModelFile model : MODELS) {
            File file = new File(modelDir(), model.name);
            if (!file.isFile() || file.length() != model.bytes) return false;
        }
        return true;
    }

    private boolean allModelsValid() {
        for (ModelFile model : MODELS) if (!modelValid(model)) return false;
        return true;
    }

    @PluginMethod
    public void status(PluginCall call) {
        JSObject result = new JSObject();
        File dir = modelDir();
        long available = dir.getUsableSpace();
        result.put("engineBundled", assetEngineAvailable());
        result.put("engineInstalled", binaryFile().isFile() && binaryFile().canExecute());
        result.put("modelsReady", allModelsMarkedValid());
        result.put("modelsTotalBytes", MODEL_PACK_BYTES);
        result.put("availableBytes", available);
        result.put("unmeteredNetwork", hasUnmeteredNetwork());
        result.put("downloadInProgress", downloading.get());
        result.put("generationInProgress", generating.get());
        JSObject files = new JSObject();
        for (ModelFile model : MODELS) {
            File f = new File(dir, model.name);
            JSObject item = new JSObject();
            item.put("sizeBytes", f.exists() ? f.length() : 0);
            item.put("expectedBytes", model.bytes);
            item.put("verified", modelMarkerValid(model));
            files.put(model.name, item);
        }
        result.put("files", files);
        call.resolve(result);
    }

    private boolean assetEngineAvailable() {
        File executable = binaryFile();
        return executable.isFile() && executable.canExecute();
    }

    @PluginMethod
    public void installEngine(PluginCall call) {
        File executable = binaryFile();
        if (!executable.isFile() || !executable.canExecute()) {
            call.reject("Le moteur natif n'est pas présent dans les bibliothèques extraites de l'APK.");
            return;
        }
        call.resolve(json("installed", true, "bytes", executable.length()));
    }

    @PluginMethod
    public void downloadModels(PluginCall call) {
        if (!downloading.compareAndSet(false, true)) {
            call.reject("Un téléchargement de modèles est déjà en cours.");
            return;
        }
        if (!hasUnmeteredNetwork()) {
            downloading.set(false);
            call.reject("Téléchargement bloqué : connecte le téléphone à un Wi-Fi non facturé. Aucun téléchargement ne partira sur le réseau mobile.");
            return;
        }
        if (modelDir().getUsableSpace() < MODEL_PACK_BYTES + 512L * 1024L * 1024L) {
            downloading.set(false);
            call.reject("Espace insuffisant : il faut environ 5,2 Go libres pour les modèles et les fichiers temporaires.");
            return;
        }
        cancelDownload = false;
        call.resolve(json("started", true));
        executor.execute(() -> {
            long completedBefore = 0;
            try {
                for (ModelFile model : MODELS) {
                    if (cancelDownload) throw new InterruptedException("Téléchargement annulé.");
                    File target = new File(modelDir(), model.name);
                    if (modelValid(model)) {
                        completedBefore += model.bytes;
                        emitDownload(model.name, completedBefore, MODEL_PACK_BYTES, "verified");
                        continue;
                    }
                    if (target.exists()) target.delete();
                    File part = new File(modelDir(), model.name + ".part");
                    downloadOne(model, part, completedBefore);
                    if (part.length() != model.bytes) throw new Exception("Taille incorrecte pour " + model.name);
                    String hash = sha256(part);
                    if (!model.sha.equals(hash)) throw new Exception("Contrôle SHA-256 incorrect pour " + model.name + " ; le fichier incomplet a été supprimé.");
                    if (!part.renameTo(target)) throw new Exception("Impossible de finaliser " + model.name);
                    writeVerificationMarker(target, model);
                    completedBefore += model.bytes;
                    emitDownload(model.name, completedBefore, MODEL_PACK_BYTES, "verified");
                }
                notifyListeners("modelDownloadComplete", json("modelsReady", modelFilesPresent()));
            } catch (Exception e) {
                notifyListeners("modelDownloadError", json("message", e.getMessage()));
            } finally {
                downloading.set(false);
                notifyListeners("modelDownloadState", json("running", false));
            }
        });
    }

    private void downloadOne(ModelFile model, File part, long completedBefore) throws Exception {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(model.url).openConnection();
            connection.setConnectTimeout(30000);
            connection.setReadTimeout(60000);
            connection.setInstanceFollowRedirects(true);
            connection.setRequestProperty("User-Agent", "ViralFactory-Android/0.1");
            connection.connect();
            int code = connection.getResponseCode();
            if (code < 200 || code >= 300) throw new Exception("Hugging Face a répondu HTTP " + code + " pour " + model.name);
            try (InputStream in = new BufferedInputStream(connection.getInputStream());
                 OutputStream out = new BufferedOutputStream(new FileOutputStream(part))) {
                byte[] buffer = new byte[1024 * 1024];
                int read;
                long current = 0;
                long lastEvent = 0;
                while ((read = in.read(buffer)) != -1) {
                    if (cancelDownload) throw new InterruptedException("Téléchargement annulé.");
                    out.write(buffer, 0, read);
                    current += read;
                    if (current - lastEvent >= 8L * 1024L * 1024L) {
                        emitDownload(model.name, completedBefore + current, MODEL_PACK_BYTES, "downloading");
                        lastEvent = current;
                    }
                }
            }
        } finally {
            if (connection != null) connection.disconnect();
        }
    }

    private void emitDownload(String name, long done, long total, String state) {
        JSObject progress = new JSObject();
        progress.put("file", name);
        progress.put("downloadedBytes", done);
        progress.put("totalBytes", total);
        progress.put("percent", Math.min(100, (int) (done * 100 / total)));
        progress.put("state", state);
        notifyListeners("modelDownloadProgress", progress);
    }

    @PluginMethod
    public void cancelDownload(PluginCall call) {
        cancelDownload = true;
        call.resolve(json("cancelRequested", true));
    }

    @PluginMethod
    public void deleteModels(PluginCall call) {
        if (downloading.get() || generating.get()) {
            call.reject("Impossible de supprimer les modèles pendant un téléchargement ou une génération.");
            return;
        }
        int deleted = 0;
        long freedBytes = 0;
        for (ModelFile model : MODELS) {
            File[] files = new File[] {
                new File(modelDir(), model.name),
                verificationMarker(model),
                new File(modelDir(), model.name + ".part")
            };
            for (File file : files) {
                if (file.isFile()) {
                    long size = file.length();
                    if (file.delete()) {
                        deleted++;
                        freedBytes += size;
                    }
                }
            }
        }
        call.resolve(json("deleted", true, "filesDeleted", deleted, "bytesFreed", freedBytes));
    }

    @PluginMethod
    public void generate(PluginCall call) {
        if (!generating.compareAndSet(false, true)) {
            call.reject("Une génération locale est déjà en cours.");
            return;
        }
        String prompt = call.getString("prompt", "").trim();
        Integer requestedFrames = call.getInt("frames");
        int frames = requestedFrames == null ? 25 : requestedFrames;
        if (frames != 17 && frames != 25 && frames != 41 && frames != 81) {
            generating.set(false);
            call.reject("Durée non prise en charge. Choisis 2, 3, 5 ou 10 secondes.");
            return;
        }
        if (prompt.length() < 8 || prompt.length() > 3500) {
            generating.set(false);
            call.reject("Le prompt doit contenir entre 8 et 3500 caractères.");
            return;
        }
        if (!binaryFile().isFile() || !modelFilesPresent()) {
            generating.set(false);
            call.reject("Installe d'abord le moteur et télécharge les trois fichiers du modèle.");
            return;
        }
        try {
            startGenerationForeground();
        } catch (Exception e) {
            generating.set(false);
            call.reject("Impossible de démarrer le service de génération en arrière-plan : " + e.getMessage());
            return;
        }
        executor.execute(() -> {
            File output = outputFile();
            if (output.exists()) output.delete();
            StringBuilder tail = new StringBuilder();
            try {
                try (FileOutputStream reset = new FileOutputStream(diagnosticsFile(), false)) {
                    reset.write(("VIRAL FACTORY ENGINE DIAGNOSTICS\n" + memorySnapshot() + "\n"
                        + "Frames=" + frames + ", resolution=240x416, steps=8\n")
                        .getBytes(java.nio.charset.StandardCharsets.UTF_8));
                }
                if (!allModelsValid()) throw new Exception("Le contrôle SHA-256 des modèles a échoué. Les fichiers sont conservés ; aucun nouveau téléchargement n'a été lancé.");
                // Verify that the native runtime can enumerate the actual phone's
                // Vulkan devices before starting the memory-intensive video model.
                String devices = listVulkanDevices();
                String vulkanDevice = "vulkan0";
                for (String line : devices.split("\\r?\\n")) {
                    String candidate = line.trim().split("[\\s\\t]+")[0].replace(":", "");
                    if (candidate.toLowerCase(Locale.ROOT).matches("vulkan[0-9]+")) {
                        vulkanDevice = candidate.toLowerCase(Locale.ROOT);
                        break;
                    }
                }
                logDiagnostic("START GENERATION " + memorySnapshot() + ", backend=" + vulkanDevice);
                File models = modelDir();
                String diffusion = new File(models, MODELS[0].name).getAbsolutePath();
                String textEncoder = new File(models, MODELS[1].name).getAbsolutePath();
                String vae = new File(models, MODELS[2].name).getAbsolutePath();
                ProcessBuilder builder = new ProcessBuilder(
                    binaryFile().getAbsolutePath(),
                    "-M", "vid_gen",
                    "--diffusion-model", diffusion,
                    "--vae", vae,
                    "--t5xxl", textEncoder,
                    "-p", prompt,
                    "-n", NEGATIVE,
                    "--cfg-scale", "6",
                    "--sampling-method", "euler",
                    "--steps", "8",
                    "--flow-shift", "3.0",
                    "-W", "240",
                    "-H", "416",
                    "--video-frames", String.valueOf(frames),
                    "--fps", "8",
                    "--vae-tiling",
                    "--flash-attn", "off",
                    "--conv-direct", "off",
                    "--backend", "diffusion=" + vulkanDevice + ",te=cpu,vae=cpu",
                    "--params-backend", "diffusion=disk,te=disk,vae=disk",
                    "--threads", "4",
                    "--log-level", "verbose",
                    "-o", output.getAbsolutePath()
                );
                builder.directory(getContext().getFilesDir());
                builder.redirectErrorStream(true);
                generationProcess = builder.start();
                Process runningProcess = generationProcess;
                Thread outputReader = new Thread(() -> {
                    try (BufferedReader reader = new BufferedReader(new InputStreamReader(runningProcess.getInputStream()))) {
                        String line;
                        while ((line = reader.readLine()) != null) {
                            synchronized (tail) {
                                if (tail.length() > 6000) tail.delete(0, 2500);
                                tail.append(line).append('\n');
                            }
                            logDiagnostic(line);
                            JSObject event = new JSObject();
                            event.put("message", line);
                            notifyListeners("localGenerationLog", event);
                        }
                    } catch (Exception readError) {
                        synchronized (tail) { tail.append("\n[lecture des logs interrompue] ").append(readError.getMessage()); }
                    }
                }, "ViralFactoryEngineLogs");
                outputReader.start();

                // Enforce the deadline independently from stdout. Reading the
                // process pipe first can block forever when the native engine hangs.
                boolean finished = runningProcess.waitFor(10, TimeUnit.MINUTES);
                if (!finished) {
                    runningProcess.destroy();
                    if (!runningProcess.waitFor(5, TimeUnit.SECONDS)) runningProcess.destroyForcibly();
                    outputReader.join(5000);
                    throw new Exception("Le moteur n'a pas terminé après 10 minutes. Le processus a été arrêté. Consulte les derniers messages techniques pour identifier une incompatibilité ou un manque de mémoire.");
                }
                outputReader.join(5000);
                int exit = runningProcess.exitValue();
                logDiagnostic("ENGINE EXIT=" + exit + ", " + memorySnapshot());
                generationProcess = null;
                if (exit != 0 || !output.isFile() || output.length() < 1024) {
                    throw new Exception("Le moteur s'est arrêté (code " + exit + "). " + tail.toString());
                }
                logDiagnostic("OUTPUT READY bytes=" + output.length());
                notifyListeners("localGenerationComplete", json("bytes", output.length(), "filename", output.getName()));
            } catch (Exception e) {
                logDiagnostic("GENERATION ERROR: " + e.getClass().getSimpleName() + ": " + e.getMessage());
                synchronized (tail) { if (tail.length() > 0) logDiagnostic("LAST ENGINE OUTPUT: " + tail); }
                notifyListeners("localGenerationError", json("message", e.getMessage()));
            } finally {
                generationProcess = null;
                generating.set(false);
                notifyListeners("localGenerationState", json("running", false));
                stopGenerationForeground();
            }
        });
        call.resolve(json("started", true, "width", 240, "height", 416, "fps", 8, "frames", frames));
    }

    @PluginMethod
    public void readVideo(PluginCall call) {
        File file = outputFile();
        if (!file.isFile()) { call.reject("Aucune vidéo locale n'est disponible."); return; }
        executor.execute(() -> {
            try {
                byte[] bytes = new byte[(int) file.length()];
                try (InputStream in = new FileInputStream(file)) {
                    int offset = 0;
                    while (offset < bytes.length) {
                        int n = in.read(bytes, offset, bytes.length - offset);
                        if (n < 0) break;
                        offset += n;
                    }
                }
                call.resolve(json("base64", Base64.encodeToString(bytes, Base64.NO_WRAP), "mimeType", "video/webm"));
            } catch (Exception e) {
                call.reject("Lecture de la vidéo impossible : " + e.getMessage());
            }
        });
    }

    @PluginMethod
    public void saveVideo(PluginCall call) {
        File source = outputFile();
        if (!source.isFile()) { call.reject("Aucune vidéo locale à enregistrer."); return; }
        executor.execute(() -> {
            Uri uri = null;
            try {
                ContentValues values = new ContentValues();
                values.put(MediaStore.Video.Media.DISPLAY_NAME, "ViralFactory-" + System.currentTimeMillis() + ".webm");
                values.put(MediaStore.Video.Media.MIME_TYPE, "video/webm");
                if (Build.VERSION.SDK_INT >= 29) {
                    values.put(MediaStore.Video.Media.RELATIVE_PATH, Environment.DIRECTORY_MOVIES + "/Viral Factory");
                    values.put(MediaStore.Video.Media.IS_PENDING, 1);
                }
                uri = getContext().getContentResolver().insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, values);
                if (uri == null) throw new Exception("Android n'a pas créé le fichier vidéo.");
                try (InputStream in = new FileInputStream(source);
                     OutputStream out = getContext().getContentResolver().openOutputStream(uri)) {
                    if (out == null) throw new Exception("Impossible d'ouvrir le fichier de destination.");
                    byte[] buffer = new byte[65536];
                    int read;
                    while ((read = in.read(buffer)) != -1) out.write(buffer, 0, read);
                }
                if (Build.VERSION.SDK_INT >= 29) {
                    ContentValues ready = new ContentValues();
                    ready.put(MediaStore.Video.Media.IS_PENDING, 0);
                    getContext().getContentResolver().update(uri, ready, null, null);
                }
                call.resolve(json("uri", uri.toString(), "saved", true));
            } catch (Exception e) {
                if (uri != null) getContext().getContentResolver().delete(uri, null, null);
                call.reject("Enregistrement impossible : " + e.getMessage());
            }
        });
    }

    @PluginMethod
    public void getGenerationDiagnostics(PluginCall call) {
        File file = diagnosticsFile();
        if (!file.isFile()) {
            call.resolve(json("text", "Aucun journal de génération n'est encore disponible."));
            return;
        }
        try (RandomAccessFile input = new RandomAccessFile(file, "r")) {
            long length = input.length();
            long start = Math.max(0, length - 24000);
            input.seek(start);
            byte[] bytes = new byte[(int) (length - start)];
            input.readFully(bytes);
            call.resolve(json("text", new String(bytes, java.nio.charset.StandardCharsets.UTF_8)));
        } catch (Exception e) {
            call.reject("Lecture du journal impossible : " + e.getMessage());
        }
    }

    @PluginMethod
    public void stopGeneration(PluginCall call) {
        Process process = generationProcess;
        if (process != null) process.destroy();
        call.resolve(json("stopRequested", true));
    }

    private static final class ModelFile {
        final String name;
        final long bytes;
        final String sha;
        final String url;
        ModelFile(String name, long bytes, String sha, String url) {
            this.name = name; this.bytes = bytes; this.sha = sha; this.url = url;
        }
    }
}
