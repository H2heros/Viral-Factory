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
async function checkHealth(){try{const h=await api("/health");$("api-state").textContent="Studio local connecté · worker GPU requis";$("api-state").previousElementSibling.style.background="#e8b75b";}catch(e){$("api-state").textContent="API indisponible";}}
function showError(message){$("error").textContent=message;$("error").classList.remove("hidden");}
function setProgress(status){$("job-state").textContent=stateLabels[status]||status.toUpperCase();$("progress-wrap").classList.remove("hidden");$("progress-label").textContent=({queued:"En attente d'un worker GPU",running:"Le moteur vidéo travaille",succeeded:"Vidéo prête",failed:"La génération a échoué",cancelled:"Tâche annulée"})[status]||status;$("progress-percent").textContent=({queued:"File",running:"Rendu en cours",succeeded:"100%",failed:"Arrêt",cancelled:"Arrêt"})[status]||"";$("progress-bar").classList.toggle("indeterminate",status==="running");$("progress-bar").style.width=({queued:"8%",running:"30%",succeeded:"100%",failed:"100%",cancelled:"100%"})[status]||"0%";}
async function refreshJob(){if(!activeJob)return;try{const job=await api("/v1/jobs/"+activeJob);setProgress(job.status);if(job.status==="succeeded"){clearInterval(pollHandle);const key=$("server-key").value.trim();const response=await fetch(serverBase()+"/v1/jobs/"+activeJob+"/video",{headers:key?{"X-API-Key":key}:{}});if(!response.ok)throw new Error("Impossible de récupérer la vidéo ("+response.status+"). Vérifie la clé API.");const blob=await response.blob();if(activeVideoUrl)URL.revokeObjectURL(activeVideoUrl);activeVideoUrl=URL.createObjectURL(blob);const video=document.createElement("video");video.controls=true;video.playsInline=true;video.src=activeVideoUrl;$("preview-screen").replaceChildren(video);$("download").href=activeVideoUrl;$("download").download="viral-factory-"+activeJob+".mp4";$("download").classList.remove("hidden");$("generate").disabled=false;}else if(job.status==="failed"||job.status==="cancelled"){clearInterval(pollHandle);$("generate").disabled=false;showError(job.error||"La tâche a été arrêtée.");}}catch(e){clearInterval(pollHandle);$("generate").disabled=false;showError(e.message);}}
$("generate").addEventListener("click",async()=>{const prompt=$("prompt").value.trim();$("error").classList.add("hidden");$("download").classList.add("hidden");if(prompt.length<8){showError("Décris ton idée avec au moins 8 caractères.");return;}const button=$("generate");button.disabled=true;button.querySelector("span").textContent="Envoi de la demande…";try{const payload=await api("/v1/jobs",{method:"POST",body:JSON.stringify({prompt,negative_prompt:activeNegativePrompt,voiceover_text:$("voiceover").value.trim(),duration_seconds:Number($("duration").value),aspect_ratio:$("ratio").value,resolution:"480p"})});const job=payload?.job??payload?.data?.job??payload?.data??payload;if(!job||typeof job.id!=="string"||!job.id.trim()){const keys=job&&typeof job==="object"?Object.keys(job).join(", "):typeof job;throw new Error("Le serveur a répondu, mais aucun identifiant de tâche valide n’a été reçu (réponse : "+keys+"). Vérifie que le téléphone et le serveur utilisent la même version de Viral Factory.");}activeJob=job.id;const shortId=job.id.slice(0,8);$("preview-screen").replaceChildren();const notice=document.createElement("div");notice.className="preview-icon";notice.textContent="✦";const heading=document.createElement("strong");heading.textContent="Ta vidéo est en préparation.";const identifier=document.createElement("span");identifier.textContent="Identifiant : "+shortId;$("preview-screen").append(notice,heading,identifier);setProgress(job.status||"queued");button.querySelector("span").textContent="Génération en cours…";pollHandle=setInterval(refreshJob,3000);await refreshJob();}catch(e){showError(e.message);button.disabled=false;button.querySelector("span").textContent="Créer ma vidéo";}});
$("save-server").addEventListener("click",()=>{localStorage.setItem("vf-server-url",serverBase());localStorage.setItem("vf-api-key",$("server-key").value.trim());checkHealth();});
checkHealth();

if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) { navigator.serviceWorker.register("/sw.js").catch(()=>{}); }

$("plan-prompt").addEventListener("click",async()=>{
  const idea=$("prompt").value.trim();
  $("error").classList.add("hidden");
  if(idea.length<8){showError("Écris d'abord ton idée pour que l'IA puisse la travailler.");return;}
  const button=$("plan-prompt");button.disabled=true;button.textContent="L'IA locale prépare ton scénario…";
  try{
    const plan=await api("/v1/creative/plan",{method:"POST",body:JSON.stringify({idea,duration_seconds:Number($("duration").value),aspect_ratio:$("ratio").value})});
    $("prompt").value=plan.enhanced_prompt;$("count").textContent=plan.enhanced_prompt.length+" / 4000";activeNegativePrompt=plan.negative_prompt||"";$("voiceover").value=plan.narration_text||"";
    const result=$("plan-result");result.replaceChildren();
    const title=document.createElement("strong");title.textContent=plan.title;result.appendChild(title);
    const details=document.createElement("div");details.textContent=plan.visual_style+" · "+plan.lighting;result.appendChild(details);
    const list=document.createElement("ol");
    plan.storyboard.forEach(scene=>{
      const item=document.createElement("li");
      const time=document.createElement("b");time.textContent=scene.timecode+" — ";item.appendChild(time);
      item.appendChild(document.createTextNode(scene.visual+" · "+scene.action+" · "+scene.camera));
      list.appendChild(item);
    });
    result.appendChild(list);result.classList.remove("hidden");
  }catch(e){showError(e.message+" Vérifie qu'Ollama est lancé sur cette machine.");}
  finally{button.disabled=false;button.textContent="✦ Optimiser avec l'IA créative locale";}
});
