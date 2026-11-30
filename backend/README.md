# Viral Factory — backend et studio local

Le backend FastAPI sert le studio web local, conserve les jobs dans SQLite et coordonne un worker GPU volontaire.

## Lancer le studio

Python 3.10+ recommandé.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Ouvrir http://127.0.0.1:8000. L'adresse loopback évite d'exposer le prototype sur le réseau. La documentation interactive est disponible sur /docs.

## Configuration

- `VIRAL_FACTORY_DB_PATH`: chemin SQLite, défaut `viral_factory.sqlite3` dans le dossier courant.
- `VIRAL_FACTORY_ARTIFACT_DIR`: dossier des MP4 reçus, défaut `artifacts/` à la racine.
- `VIRAL_FACTORY_API_KEY`: clé facultative pour protéger les routes `/v1/*`. Si elle est activée, le studio web doit aussi être configuré pour envoyer cette clé ; pour les premiers essais locaux, laisser cette variable vide.
- `VIRAL_FACTORY_WORKER_KEY`: secret obligatoire pour les routes `/internal/worker/*`. Envoyer via `X-Worker-Key`.

Ne jamais mettre la clé worker dans le navigateur ou dans un APK.

## Assistant créatif local

Voir [PLANNER.md](PLANNER.md) pour installer Ollama et activer le directeur créatif local. Cette fonction est facultative et ne nécessite aucune API LLM hébergée.

## Worker GPU

Voir [worker/README.md](worker/README.md). Le worker utilise la même clé worker que l'API, réclame les jobs, renouvelle son bail, lance uniquement le script LongCat fixe, vérifie le MP4 et l'envoie au backend.

## Endpoints

- `GET /`: studio.
- `GET /health`: état de l'API ; `generation_ready` reste faux tant qu'un essai GPU réel n'a pas été validé.
- `POST /v1/jobs`, `GET /v1/jobs/{id}`, `POST /v1/jobs/{id}/cancel`.
- `GET /v1/jobs/{id}/video`: téléchargement/lecture d'un MP4 réellement reçu.
- `POST /internal/worker/claim`, `heartbeat`, `artifact`, `fail`.

## Tests

```bash
python -m pytest -q
```

Les tests couvrent l'API, les transitions de jobs, l'expiration des baux, l'authentification worker et le transfert MP4. Ils ne remplacent pas un rendu réel sur GPU.

## Limites

Prototype mono-machine ; SQLite n'est pas une file distribuée de production. Il manque encore comptes utilisateurs, quotas, modération, révocation/inscription de workers, stockage objet, observabilité et base distribuée avant tout déploiement public.
