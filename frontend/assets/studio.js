const $=id=>document.getElementById(id);
let activeJob=null,pollHandle=null,activeNegativePrompt="",activeVideoUrl=null;
const savedServer=localStorage.getItem("vf-server-url")||"";
const savedKey=localStorage.getItem("vf-api-key")||"";
$("server-url").value=savedServer;
$("server-key").value=savedKey;
function serverBase(){return $("server-url").value.trim().replace(/\/$/,"");}
const stateLabels={queued:"DANS LA FILE",running:"GÉNÉRATION",succeeded:"TERMINÉ",failed:"ÉCHEC",cancelled:"ANNULÉ"};
$("prompt").addEventListener("input",()=>{$("count").textContent=$("prompt").value.length+" / 4000";activeNegativePrompt="";});
async function api(path,options={}){const key=$("server-key").value.trim();const response=await fetch(serverBase()+path,{...options,headers:{"Content-Type":"application/json",...(key?{"X-API-Key":key}:{}),...(options.headers||{})}});const data=await response.json().catch(()=>({detail:"Réponse serveur illisible"}));if(!response.ok)throw new Error(data.detail||"Erreur serveur "+response.status);return data;}
async function checkHealth(){try{const h=await api("/health");$("api-state").textContent=h.generation_ready?"Moteur GPU prêt":"Studio connecté · worker GPU requis";$("api-state").previousElementSibling.style.background=h.generation_ready?"#6ee7d2":"#e8b75b";}catch(e){$("api-state").textContent="API indisponible";}}
function showError(message){$("error").textContent=message;$("error").classList.remove("hidden");}
function setProgress(status){$("job-state").textContent=stateLabels[status]||status.toUpperCase();$("progress-wrap").classList.remove("hidden");$("progress-label").textContent=({queued:"En attente d'un worker GPU",running:"Le moteur vidéo travaille",succeeded:"Vidéo prête",failed:"La génération a échoué",cancelled:"Tâche annulée"})[status]||status;$("progress-percent").textContent=({queued:"File",running:"Rendu en cours",succeeded:"100%",failed:"Arrêt",cancelled:"Arrêt"})[status]||"";$("progress-bar").classList.toggle("indeterminate",status==="running");$("progress-bar").style.width=({queued:"8%",running:"30%",succeeded:"100%",failed:"100%",cancelled:"100%"})[status]||"0%";$("cancel-job").classList.toggle("hidden",status!=="queued"&&status!=="running");}
function showJobPlaceholder(job){$("preview-screen").replaceChildren();const icon=document.createElement("div");icon.className="preview-icon";icon.textContent="✦";const heading=document.createElement("strong");heading.textContent="Ta vidéo est en préparation.";const identifier=document.createElement("span");identifier.textContent="Identifiant : "+job.id.slice(0,8);$("preview-screen").append(icon,heading,identifier);}
async function refreshHistory(){let jobs=[];try{jobs=await api("/v1/jobs?limit=12");}catch(e){}const local=(()=>{try{return JSON.parse(localStorage.getItem("vf-ltx-history")||"[]");}catch{return [];}})();jobs=[...jobs,...local].sort((a,b)=>new Date(b.created_at)-new Date(a.created_at)).slice(0,15);const list=$("job-history");list.replaceChildren();if(!jobs.length){const empty=document.createElement("span");empty.className="history-empty";empty.textContent="Aucune création pour le moment.";list.appendChild(empty);return;}for(const job of jobs){const item=document.createElement("button"),prompt=document.createElement("span"),meta=document.createElement("small");item.type="button";item.className="history-item"+(job.id===activeJob?" selected":"");prompt.className="history-prompt";prompt.textContent=job.prompt;meta.textContent=(job.provider==="ltx25"?"LTX-2.5 · ":"LongCat · ")+(job.provider==="ltx25"?"LTX-2.5 · ":"LongCat · ")+(stateLabels[job.status]||job.status)+" · "+new Date(job.created_at).toLocaleString("fr-FR");item.append(prompt,meta);item.addEventListener("click",()=>{if(job.provider==="ltx25"){activeJob=job.id;setProgress("succeeded");const player=document.createElement("video");player.controls=true;player.playsInline=true;player.src=job.video_url;$("preview-screen").replaceChildren(player);$("download").href=job.video_url;$("download").target="_blank";$("download").rel="noopener";$("download").textContent="Ouvrir / télécharger la vidéo ↓";$("download").classList.remove("hidden");$("job-state").textContent="TERMINÉ";activeJob=job.id;return;}selectJob(job);});list.appendChild(item);}}async function selectJob(job){activeJob=job.id;localStorage.setItem("vf-active-job",activeJob);$("error").classList.add("hidden");$("download").classList.add("hidden");showJobPlaceholder(job);setProgress(job.status);if(pollHandle)clearInterval(pollHandle);await refreshJob();if(job.status==="queued"||job.status==="running")pollHandle=setInterval(refreshJob,4000);await refreshHistory();}
async function refreshJob(){if(!activeJob)return;try{const job=await api("/v1/jobs/"+activeJob);setProgress(job.status);if(job.status==="succeeded"){if(pollHandle)clearInterval(pollHandle);const key=$("server-key").value.trim();const response=await fetch(serverBase()+"/v1/jobs/"+activeJob+"/video",{headers:key?{"X-API-Key":key}:{}});if(!response.ok)throw new Error("Impossible de récupérer la vidéo ("+response.status+"). Vérifie la clé API.");const blob=await response.blob();if(activeVideoUrl)URL.revokeObjectURL(activeVideoUrl);activeVideoUrl=URL.createObjectURL(blob);const video=document.createElement("video");video.controls=true;video.playsInline=true;video.src=activeVideoUrl;$("preview-screen").replaceChildren(video);$("download").href=activeVideoUrl;$("download").download="viral-factory-"+activeJob+".mp4";$("download").classList.remove("hidden");$("generate").disabled=false;$("generate").querySelector("span").textContent="Créer une autre vidéo";localStorage.removeItem("vf-active-job");await refreshHistory();}else if(job.status==="failed"||job.status==="cancelled"){if(pollHandle)clearInterval(pollHandle);$("generate").disabled=false;$("generate").querySelector("span").textContent="Créer une autre vidéo";localStorage.removeItem("vf-active-job");showError(job.error||"La tâche a été arrêtée.");await refreshHistory();}}catch(e){if(pollHandle)clearInterval(pollHandle);$("generate").disabled=false;showError(e.message);}}
const localPlugin=window.Capacitor?.Plugins?.ViralFactoryLocal;
let localVideoUrl=null;
async function refreshLocalStatus(){
  const panel=$("local-engine-panel");
  if(!panel)return;
  if(!localPlugin){$("local-engine-status").textContent="Cette fonction nécessite l’APK Android de test. Elle n’est pas disponible dans le navigateur.";return;}
  try{
    const s=await localPlugin.status();
    $("local-engine-status").textContent=
      "Moteur : "+(s.engineInstalled?"installé":"à installer")+"\\n"+
      "Modèles : "+(s.modelsReady?"vérifiés et prêts":"à télécharger / vérifier")+"\\n"+
      "Espace libre : "+(s.availableBytes/1073741824).toFixed(2)+" Go\\n"+
      "Réseau Wi-Fi non facturé : "+(s.unmeteredNetwork?"oui":"non — téléchargement bloqué");
    $("local-install-engine").disabled=s.engineInstalled||!s.engineBundled;
    $("local-install-engine").textContent=s.engineInstalled?"Moteur installé":(s.engineBundled?"Installer le moteur":"Moteur absent de cet APK");
    $("local-download-models").disabled=s.modelsReady||!s.unmeteredNetwork||s.downloadInProgress;
    $("local-download-models").textContent=s.modelsReady?"Modèles déjà téléchargés et vérifiés":(s.downloadInProgress?"Téléchargement en cours…":"Télécharger les modèles (4,73 Go)");
    $("local-delete-models").classList.toggle("hidden",!s.modelsReady);
    $("local-delete-models").disabled=s.downloadInProgress||s.generationInProgress;
    $("generate").disabled=!s.engineInstalled||!s.modelsReady||s.generationInProgress;
  }catch(e){$("local-engine-status").textContent="État local indisponible : "+e.message;}
}
if($("engine")){
  let savedRatio=null;
  let savedDuration=null;
  const updateEnginePanel=()=>{
    const local=$("engine").value==="wan-local";
    $("local-engine-panel")?.classList.toggle("hidden",!local);
    $("server-config")?.classList.toggle("hidden",local);
    if(local&&savedRatio===null){savedRatio=$("ratio").value;$("ratio").value="16:9";}
    else if(!local&&savedRatio!==null){$("ratio").value=savedRatio;savedRatio=null;}
    if(local&&savedDuration===null){savedDuration=$("duration").value;if(!["3","5","10"].includes(savedDuration))$("duration").value="3";}
    else if(!local&&savedDuration!==null){$("duration").value=savedDuration==="10"?"3":savedDuration;savedDuration=null;}
    [...$("duration").options].forEach(option=>{option.disabled=local?!["3","5","10"].includes(option.value):option.value==="10";option.hidden=option.disabled;});
    $("engine-note").textContent=local
      ?"Mode local : après installation des modèles, le prompt et le rendu restent sur ce téléphone. Aucun compte, abonnement, crédit ou serveur GPU n’est utilisé. Le premier test est volontairement court."
      :($("engine").value==="ltx25"
        ?"Sans GPU local ni compte Hugging Face : prompt transmis directement au Space public Lightricks. File et quota gratuits limités. N’envoie pas d’informations privées."
        :"LongCat nécessite un worker GPU personnel compatible.");
    $("quality-label").textContent=local?"Test local · 240×416 · vertical":($("engine").value==="ltx25"?"HD · LTX-2.5":"GPU personnel");
    $("duration").disabled=false;
    $("ratio").disabled=local;
    $("generate").disabled=local?$("generate").disabled:false;
    $("voiceover-wrap").classList.toggle("hidden",local);
    if(local)refreshLocalStatus();
  };
  $("engine").addEventListener("change",updateEnginePanel);
  updateEnginePanel();
}
if(localPlugin){
  localPlugin.addListener("modelDownloadProgress",p=>{
    $("local-model-progress").classList.remove("hidden");
    $("local-model-label").textContent=p.file+" · "+(p.state==="verified"?"vérifié":(p.downloadedBytes/1073741824).toFixed(2)+" Go téléchargés");
    $("local-model-percent").textContent=p.percent+"%";
    $("local-model-bar").style.width=p.percent+"%";
  });
  localPlugin.addListener("modelDownloadComplete",async()=>{
    $("local-model-progress").classList.add("hidden");
    await refreshLocalStatus();
    $("local-engine-status").textContent+="\\nTous les modèles ont passé le contrôle SHA-256.";
  });
  localPlugin.addListener("modelDownloadError",async p=>{showError("Téléchargement des modèles : "+p.message);await refreshLocalStatus();});
  localPlugin.addListener("modelDownloadState",async p=>{if(!p.running)await refreshLocalStatus();});
  localPlugin.addListener("localGenerationLog",p=>{
    $("progress-label").textContent=(p.message||"Rendu local").slice(0,110);
  });
  localPlugin.addListener("localGenerationComplete",async()=>{
    try{
      const data=await localPlugin.readVideo();
      const raw=atob(data.base64),bytes=new Uint8Array(raw.length);
      for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
      const blob=new Blob([bytes],{type:data.mimeType||"video/webm"});
      if(localVideoUrl)URL.revokeObjectURL(localVideoUrl);
      localVideoUrl=URL.createObjectURL(blob);
      const player=document.createElement("video");player.controls=true;player.playsInline=true;player.src=localVideoUrl;
      $("preview-screen").replaceChildren(player);
      $("download").href=localVideoUrl;$("download").download="viral-factory-local.webm";$("download").classList.remove("hidden");
      $("local-save-video").classList.remove("hidden");
      setProgress("succeeded");
    }catch(e){showError("Vidéo générée, mais impossible de l’afficher : "+e.message);}
    await refreshLocalStatus();
  });
  localPlugin.addListener("localGenerationError",async p=>{setProgress("failed");showError("Génération locale : "+p.message);await refreshLocalStatus();});
  localPlugin.addListener("localGenerationState",async p=>{if(!p.running){$("generate").disabled=false;$("generate").querySelector("span").textContent="Créer ma vidéo";await refreshLocalStatus();}});
  $("local-install-engine")?.addEventListener("click",async()=>{
    $("local-install-engine").disabled=true;
    try{await localPlugin.installEngine();await refreshLocalStatus();}catch(e){showError(e.message);$("local-install-engine").disabled=false;}
  });
  $("local-download-models")?.addEventListener("click",async()=>{
    $("local-download-models").disabled=true;
    try{await localPlugin.downloadModels();$("local-model-progress").classList.remove("hidden");$("local-model-label").textContent="Téléchargement Wi-Fi démarré";}catch(e){showError(e.message);await refreshLocalStatus();}
  });
  $("local-delete-models")?.addEventListener("click",async()=>{
    if(!window.confirm("Supprimer les 4,73 Go de modèles enregistrés sur ce téléphone ? Cette action ne peut pas être annulée."))return;
    const button=$("local-delete-models");button.disabled=true;
    try{
      await localPlugin.deleteModels();
      $("local-model-progress").classList.add("hidden");
      await refreshLocalStatus();
      $("local-engine-status").textContent="Modèles supprimés. Tu pourras les télécharger à nouveau quand tu le souhaites.";
    }catch(e){showError("Suppression des modèles : "+e.message);await refreshLocalStatus();}
  });
  $("local-save-video")?.addEventListener("click",async()=>{
    try{const r=await localPlugin.saveVideo();$("local-save-video").textContent="Vidéo enregistrée dans Movies / Viral Factory";}catch(e){showError(e.message);}
  });
  $("local-show-diagnostics")?.addEventListener("click",async()=>{
    const button=$("local-show-diagnostics"),output=$("local-diagnostics-output");
    button.disabled=true;
    try{
      const report=await localPlugin.getGenerationDiagnostics();
      output.textContent=report.text||"Aucun journal disponible.";
      output.classList.remove("hidden");
      button.textContent="Actualiser le diagnostic du moteur";
    }catch(e){showError("Lecture du diagnostic : "+e.message);}
    finally{button.disabled=false;}
  });
}
$("generate").addEventListener("click",async()=>{const prompt=$("prompt").value.trim();$("error").classList.add("hidden");$("download").classList.add("hidden");$("local-save-video")?.classList.add("hidden");if(prompt.length<8){showError("Décris ton idée avec au moins 8 caractères.");return;}if($("engine")?.value==="wan-local"){
  if(!localPlugin){showError("Installe l’APK Android Viral Factory avec le moteur local intégré.");return;}
  $("generate").disabled=true;$("generate").querySelector("span").textContent="Préparation du moteur local…";
  try{const frames=Number($("local-duration")?.value||25);await localPlugin.generate({prompt,frames});setProgress("running");$("progress-label").textContent="Wan2.1 démarre sur le téléphone…";$("generate").querySelector("span").textContent="Génération locale…";}
  catch(e){$("generate").disabled=false;$("generate").querySelector("span").textContent="Créer ma vidéo";showError(e.message);}
  return;
}if($("engine")?.value==="ltx25"){if(!window.ViralFactoryLTX){showError("Le moteur LTX-2.5 n’est pas encore chargé. Recharge la page.");return;}await window.ViralFactoryLTX(prompt);return;}const button=$("generate");button.disabled=true;button.querySelector("span").textContent="Envoi de la demande…";try{const job=await api("/v1/jobs",{method:"POST",body:JSON.stringify({prompt,negative_prompt:activeNegativePrompt,voiceover_text:$("voiceover").value.trim(),duration_seconds:Number($("duration").value),aspect_ratio:$("ratio").value,resolution:"480p"})});if(!job||typeof job.id!=="string"||!job.id.trim())throw new Error("Le serveur n'a pas renvoyé d'identifiant de tâche valide.");activeJob=job.id;localStorage.setItem("vf-active-job",activeJob);showJobPlaceholder(job);setProgress(job.status||"queued");button.querySelector("span").textContent="Génération en cours…";if(pollHandle)clearInterval(pollHandle);pollHandle=setInterval(refreshJob,4000);await refreshJob();await refreshHistory();}catch(e){showError(e.message);button.disabled=false;button.querySelector("span").textContent="Créer ma vidéo";}});
$("cancel-job").addEventListener("click",async()=>{const button=$("cancel-job");if($("engine")?.value==="wan-local"&&localPlugin){button.disabled=true;try{await localPlugin.stopGeneration();showError("Arrêt de la génération locale demandé.");}catch(e){showError(e.message);}finally{button.disabled=false;}return;}if(!activeJob)return;button.disabled=true;try{const job=await api("/v1/jobs/"+activeJob+"/cancel",{method:"POST"});setProgress(job.status);if(pollHandle)clearInterval(pollHandle);$("generate").disabled=false;$("generate").querySelector("span").textContent="Créer une autre vidéo";localStorage.removeItem("vf-active-job");showError("La tâche en attente a été annulée.");await refreshHistory();}catch(e){showError(e.message);}finally{button.disabled=false;}});
$("refresh-history").addEventListener("click",refreshHistory);
$("save-server").addEventListener("click",()=>{localStorage.setItem("vf-server-url",serverBase());localStorage.setItem("vf-api-key",$("server-key").value.trim());checkHealth();refreshHistory();});
checkHealth();refreshHistory();
const restoredJob=localStorage.getItem("vf-active-job");if(restoredJob&&serverBase()){activeJob=restoredJob;refreshJob().then(()=>{if($("job-state").textContent==="DANS LA FILE"||$("job-state").textContent==="GÉNÉRATION")pollHandle=setInterval(refreshJob,4000);});}
if("serviceWorker" in navigator&&(location.protocol==="https:"||location.hostname==="localhost"||location.hostname==="127.0.0.1")){navigator.serviceWorker.register("/sw.js").catch(()=>{});}
$("plan-prompt").addEventListener("click",async()=>{const idea=$("prompt").value.trim();$("error").classList.add("hidden");if(idea.length<8){showError("Écris d'abord ton idée pour que l'IA puisse la travailler.");return;}const button=$("plan-prompt");button.disabled=true;button.textContent="L'IA locale prépare ton scénario…";try{const plan=await api("/v1/creative/plan",{method:"POST",body:JSON.stringify({idea,duration_seconds:Number($("duration").value),aspect_ratio:$("ratio").value})});$("prompt").value=plan.enhanced_prompt;$("count").textContent=plan.enhanced_prompt.length+" / 4000";activeNegativePrompt=plan.negative_prompt||"";$("voiceover").value=plan.narration_text||"";const result=$("plan-result");result.replaceChildren();const title=document.createElement("strong");title.textContent=plan.title;result.appendChild(title);const details=document.createElement("div");details.textContent=plan.visual_style+" · "+plan.lighting;result.appendChild(details);const list=document.createElement("ol");plan.storyboard.forEach(scene=>{const item=document.createElement("li");const time=document.createElement("b");time.textContent=scene.timecode+" — ";item.appendChild(time);item.appendChild(document.createTextNode(scene.visual+" · "+scene.action+" · "+scene.camera));list.appendChild(item);});result.appendChild(list);result.classList.remove("hidden");}catch(e){showError(e.message+" Vérifie qu'Ollama est lancé sur cette machine.");}finally{button.disabled=false;button.textContent="✦ Optimiser avec l'IA créative locale";}});

const probeButton = $("probe-device");
if (probeButton) {
  probeButton.addEventListener("click", async () => {
    const report = $("device-report");
    probeButton.disabled = true;
    probeButton.textContent = "Analyse du matériel…";
    report.textContent = "Lecture des caractéristiques Android et interrogation du pilote Vulkan…";
    try {
      const plugin = window.Capacitor?.Plugins?.ViralFactoryDevice;
      if (!plugin?.probe) {
        throw new Error("Le diagnostic natif est disponible dans l'APK Android de test, pas dans le navigateur.");
      }
      const info = await plugin.probe();
      const lines = [
        "APPAREIL",
        [info.manufacturer, info.model].filter(Boolean).join(" "),
        "SoC / matériel : " + [info.hardware, info.board].filter(Boolean).join(" / "),
        "Android : " + info.androidRelease + " (API " + info.sdkInt + ")",
        "ABI : " + info.supportedAbis,
        "",
        "MÉMOIRE ET STOCKAGE",
        "RAM totale : " + (info.totalRamBytes / 1073741824).toFixed(2) + " Go",
        "RAM disponible : " + (info.availableRamBytes / 1073741824).toFixed(2) + " Go",
        "Stockage disponible : " + (info.availableStorageBytes / 1073741824).toFixed(2) + " Go",
        "État mémoire faible : " + (info.lowMemory ? "oui" : "non"),
        "État thermique Android : " + info.thermalStatus,
        "",
        "VULKAN NATIF"
      ];
      const vulkan = info.vulkan || {};
      lines.push("Instance Vulkan : " + (vulkan.available ? "créée" : "indisponible"));
      lines.push("Nombre de GPU détectés : " + (vulkan.deviceCount ?? 0));
      for (const [index, gpu] of (vulkan.devices || []).entries()) {
        const version = gpu.apiVersion;
        const major = (version >>> 22) & 0x7f;
        const minor = (version >>> 12) & 0x3ff;
        const patch = version & 0xfff;
        lines.push("");
        lines.push("GPU " + (index + 1) + " : " + gpu.name);
        lines.push("API Vulkan : " + major + "." + minor + "." + patch);
        lines.push("Mémoire heap locale déclarée : " + (gpu.deviceLocalHeapBytes / 1073741824).toFixed(2) + " Go");
        lines.push("File de calcul : " + (gpu.computeQueue ? "oui" : "non"));
        lines.push("File graphique : " + (gpu.graphicsQueue ? "oui" : "non"));
      }
      if (info.vulkanProbeError) lines.push("Erreur du module natif : " + info.vulkanProbeError);
      lines.push("", "Important : détecter Vulkan ne prouve pas encore que les shaders Wan fonctionnent correctement. Le vrai test sera un rendu MP4 hors ligne.");
      report.textContent = lines.join("\n");
      report.dataset.result = JSON.stringify(info);
    } catch (error) {
      report.textContent = error?.message || String(error);
    } finally {
      probeButton.disabled = false;
      probeButton.textContent = "Relancer l'analyse";
    }
  });
}
