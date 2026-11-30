# Worker GPU LongCat — exécution continue

Le worker est séparé de l'API et doit être lancé uniquement sur une machine dont le propriétaire accepte explicitement l'utilisation du ou des GPU.

## 1. Préparer les sources et les poids

À la racine du dépôt :

```bash
git submodule update --init --recursive
conda create -n viral-factory-gpu python=3.10
conda activate viral-factory-gpu

# Stack CUDA 12.4 / PyTorch recommandée dans le quick start officiel LongCat
pip install torch==2.6.0+cu124 torchvision==0.21.0+cu124 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124
pip install ninja psutil packaging
pip install flash_attn==2.7.4.post1
pip install -r engine/LongCat-Video/requirements.txt

# Dépendances du worker et poids officiels
pip install -r backend/requirements.txt
pip install "huggingface_hub[cli]"
huggingface-cli download meituan-longcat/LongCat-Video --local-dir ./weights/LongCat-Video
```

Utiliser le stack CUDA/PyTorch recommandé par le dépôt officiel, dans un environnement isolé. Le worker exige un ou plusieurs GPU NVIDIA compatibles BF16 et suffisamment de VRAM. LongCat utilise le parallélisme de contexte officiel quand plusieurs GPU sont configurés.

## 2. Démarrer l'API locale

Dans un second terminal :

```bash
cd backend
export VIRAL_FACTORY_WORKER_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
mkdir -p ../data
export VIRAL_FACTORY_DB_PATH="../data/viral-factory.sqlite3"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Garder la clé secrète pour le terminal worker. Ne jamais la mettre dans le navigateur ou l'application cliente.

## 3. Démarrer le worker

Depuis la racine du dépôt, dans le même environnement CUDA/Python :

```bash
export VIRAL_FACTORY_API_URL=http://127.0.0.1:8000
export VIRAL_FACTORY_WORKER_KEY="LA_MEME_CLE"
export VIRAL_FACTORY_WORKER_ID=ma-machine-gpu
export LONGCAT_GPU_COUNT=1
python backend/worker/worker.py
```

Au démarrage, le worker vérifie les checkpoints, CUDA, BF16, le nombre de GPU, les dépendances vidéo et le chargement du pipeline LongCat avant de réclamer le moindre job. Il renouvelle ensuite son bail toutes les 30 secondes, lance uniquement le script LongCat fixe, vérifie le conteneur MP4, puis téléverse le résultat vers l'API locale. Ctrl+C arrête le processus de génération et le worker.

## Capacités et limites actuelles

- Un ou plusieurs GPU NVIDIA visibles sur une même machine ; régler `LONGCAT_GPU_COUNT` sur le nombre de GPU à utiliser. Le nombre doit correspondre aux GPU réellement visibles.
- 480p uniquement ; le mode 720p n'est pas activé.
- Le ratio 9:16, 16:9 ou 1:1 est transmis au pipeline sous forme de dimensions dédiées ; chaque forme doit encore être visuellement validée sur GPU.
- Les durées de 3 à 9 secondes sont converties en nombres d'images compatibles avec la contrainte temporelle 4n+1 du pipeline, à 15 fps.
- Les checkpoints ne sont pas inclus dans Git et doivent être téléchargés séparément.
- Aucun test de génération n'est revendiqué tant qu'un rendu réel n'a pas été obtenu sur GPU.

## Référence

Le guide d'installation, les versions CUDA/PyTorch, le téléchargement des checkpoints et la commande de génération doivent rester alignés sur le [quick start officiel LongCat-Video](https://github.com/meituan-longcat/LongCat-Video#quick-start).


## 4. Audio optionnelle locale

Voir AUDIO.md. Pour une voix, installer Piper et configurer PIPER_MODEL. Pour une musique, configurer VIRAL_FACTORY_MUSIC_FILE avec un fichier dont tu possèdes les droits. ffmpeg est nécessaire pour le mixage. Sans configuration audio, le MP4 reste volontairement silencieux.
