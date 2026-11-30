# Worker GPU LongCat — exécution continue

Le worker est séparé de l'API et doit être lancé uniquement sur une machine dont le propriétaire accepte l'utilisation du GPU.

## 1. Préparer les sources et les poids

À la racine du dépôt :

```bash
git submodule update --init --recursive
python -m pip install -r engine/LongCat-Video/requirements.txt
pip install httpx
huggingface-cli download meituan-longcat/LongCat-Video --local-dir ./weights/LongCat-Video
```

Utiliser le stack CUDA/PyTorch recommandé par le dépôt officiel, dans un environnement Python isolé. Le worker actuel exige un GPU NVIDIA compatible BF16 et suffisamment de VRAM.

## 2. Démarrer l'API locale

```bash
cd backend
python -m pip install -r requirements.txt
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
python backend/worker/worker.py
```

Le worker réclame les tâches, renouvelle son bail toutes les 30 secondes, lance uniquement le script LongCat fixe, vérifie le conteneur MP4, puis téléverse le résultat vers l'API locale. Ctrl+C arrête le processus de polling.

## Capacités et limites actuelles

- Un seul GPU visible par worker.
- 480p uniquement ; le mode 720p n'est pas activé.
- Le ratio 9:16, 16:9 ou 1:1 est transmis au pipeline sous forme de dimensions dédiées ; chaque forme doit encore être visuellement validée sur GPU.
- Les durées de 3 à 9 secondes sont converties en nombres d'images compatibles avec la contrainte temporelle 4n+1 du pipeline, à 15 fps.
- Les checkpoints ne sont pas inclus dans Git et doivent être téléchargés séparément.
- Aucun test de génération n'est revendiqué tant qu'un rendu réel n'a pas été obtenu sur GPU.
