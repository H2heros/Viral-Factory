# Worker GPU LongCat — exécution continue

Le worker est volontairement séparé de l'API et ne doit être lancé que sur une machine dont le propriétaire accepte l'utilisation du GPU.

## 1. Préparer le modèle

À la racine du dépôt, initialiser le sous-module et télécharger les checkpoints officiels :

```bash
git submodule update --init --recursive
python -m pip install -r engine/LongCat-Video/requirements.txt
pip install httpx
huggingface-cli download meituan-longcat/LongCat-Video --local-dir ./weights/LongCat-Video
```

Utiliser le stack CUDA/PyTorch recommandé par le dépôt officiel. Le modèle exige une machine NVIDIA compatible BF16 et suffisamment de VRAM. L'installation doit être faite dans un environnement Python isolé.

## 2. Démarrer l'API locale

```bash
cd backend
python -m pip install -r requirements.txt
export VIRAL_FACTORY_WORKER_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
mkdir -p ../data\nmkdir -p ../data\nexport VIRAL_FACTORY_DB_PATH="../data/viral-factory.sqlite3"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Conserver la même clé worker dans le terminal du worker. Ne jamais mettre cette clé dans le navigateur ou l'application cliente.

## 3. Démarrer le worker

Depuis la racine du dépôt, dans le même environnement CUDA/Python :

```bash
export VIRAL_FACTORY_API_URL=http://127.0.0.1:8000
export VIRAL_FACTORY_WORKER_KEY="LA_MEME_CLE"
export VIRAL_FACTORY_WORKER_ID=ma-machine-gpu
python backend/worker/worker.py
```

Le worker réclame les tâches, renouvelle son bail, lance uniquement le script LongCat fixe, vérifie le MP4, puis l'envoie à l'API locale. Ctrl+C arrête le worker. Il n'exécute jamais une commande reçue depuis le client.

## Limites actuelles

- Un seul GPU visible par worker.
- 480p uniquement ; le mode 720p n'est pas activé dans cette première intégration.
- Le ratio d'affichage est géré côté studio, mais LongCat T2V utilise actuellement son format de génération 832×480.
- Le modèle n'est pas inclus dans Git et son téléchargement est volumineux.
- Aucun test de génération n'est revendiqué avant une exécution réelle sur GPU.
