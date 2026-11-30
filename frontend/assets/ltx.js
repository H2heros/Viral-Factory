const $ = id => document.getElementById(id);
const SPACE = "Lightricks/LTX-2.5";
window.ViralFactoryLTX = async function(prompt) {
  const button = $("generate");
  button.disabled = true;
  button.querySelector("span").textContent = "Connexion au GPU public…";
  $("error").classList.add("hidden");
  $("job-state").textContent = "LTX-2.5";
  $("progress-wrap").classList.remove("hidden");
  $("progress-label").textContent = "Connexion à Hugging Face";
  $("progress-percent").textContent = "GPU partagé";
  $("progress-bar").classList.add("indeterminate");
  try {
    const { Client } = await import("https://cdn.jsdelivr.net/npm/@gradio/client@2.5.0/dist/browser.js");
    const client = await Client.connect(SPACE);
    button.querySelector("span").textContent = "Génération sur le GPU distant…";
    $("progress-label").textContent = "Rendu LTX-2.5 sur le GPU public — cela peut prendre plusieurs minutes";
    const dims = {
      "9:16": { height: 896, width: 512 },
      "16:9": { height: 512, width: 896 },
      "1:1": { height: 512, width: 512 }
    }[$("ratio").value];
    const seed = Math.floor(Math.random() * 2147483647);
    const result = await client.predict("/run", {
      prompt, image_path: null, height: dims.height, width: dims.width,
      duration_s: Number($("duration").value), seed, decoder: "conv",
      auto_len: false, randomize_seed: true, do_enhance: true
    });
    const [video, usedPrompt, seedUsed, lengthGenerated] = result.data || [];
    const videoUrl = video?.url || video?.path;
    if (!videoUrl) throw new Error("Le moteur n'a pas renvoyé de fichier vidéo exploitable.");
    const player = document.createElement("video");
    player.controls = true;
    player.playsInline = true;
    player.src = videoUrl;
    $("preview-screen").replaceChildren(player);
    $("download").href = videoUrl;
    $("download").target = "_blank";
    $("download").rel = "noopener";
    $("download").textContent = "Ouvrir / télécharger la vidéo ↓";
    $("download").classList.remove("hidden");
    $("progress-bar").classList.remove("indeterminate");
    $("progress-bar").style.width = "100%";
    $("progress-label").textContent = "Vidéo générée par LTX-2.5";
    $("progress-percent").textContent = lengthGenerated || "Terminé";
    $("job-state").textContent = "TERMINÉ";
    const history = JSON.parse(localStorage.getItem("vf-ltx-history") || "[]");
    history.unshift({
      id: "ltx-" + Date.now(), provider: "ltx25", status: "succeeded",
      prompt, video_url: videoUrl, created_at: new Date().toISOString(),
      used_prompt: usedPrompt, seed: seedUsed, length: lengthGenerated
    });
    localStorage.setItem("vf-ltx-history", JSON.stringify(history.slice(0, 12)));
    $("generate").querySelector("span").textContent = "Créer une autre vidéo";
    window.dispatchEvent(new CustomEvent("vf-history-updated"));
  } catch (error) {
    const message = error?.message || String(error);
    let hint = "Le GPU public peut être occupé ou indisponible. Réessaie plus tard.";
    if (/quota/i.test(message)) hint = "Le quota anonyme gratuit est limité. Attends son renouvellement ; aucun paiement ne sera déclenché par Viral Factory.";
    $("error").textContent = message + " " + hint;
    $("error").classList.remove("hidden");
    $("job-state").textContent = "ÉCHEC";
    $("progress-bar").classList.remove("indeterminate");
    $("progress-bar").style.width = "100%";
  } finally {
    button.disabled = false;
    button.querySelector("span").textContent = "Créer une autre vidéo";
  }
};
function updateEngineUI() {
  const ltx = $("engine").value === "ltx25";
  $("server-config").classList.toggle("hidden", ltx);
  $("voiceover-wrap").classList.toggle("hidden", ltx);
  $("plan-prompt").classList.toggle("hidden", ltx);
  $("quality-label").textContent = ltx ? "512×896 · LTX-2.5" : "480p · LongCat";
  $("engine-note").textContent = ltx
    ? "Sans GPU local ni compte Hugging Face : prompt transmis directement au Space public Lightricks. Quota anonyme Hugging Face : 2 min GPU par jour. LTX-2.5 utilise un GPU xlarge (quota consommé ×2) : un clip court peut épuiser le quota. Prompt transmis au Space public ; n’envoie rien de privé."
    : "Le rendu se fait sur un GPU que tu contrôles. Configure l'adresse du serveur local et démarre le worker LongCat.";
  for (const option of $("duration").options) option.disabled = ltx && Number(option.value) > 3;
  if (ltx && Number($("duration").value) > 5) $("duration").value = "5";
  $("api-state").textContent = ltx ? "Mode LTX-2.5 public · sans compte" : "Connexion au serveur LongCat requise";
}
$("engine").addEventListener("change", updateEngineUI);
window.addEventListener("vf-history-updated", () => { if (typeof window.refreshHistory === "function") window.refreshHistory(); });
updateEngineUI();
