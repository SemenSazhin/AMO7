# Lab-07 — MLflow Model Registry

Продолжение lab-06 (этап 3, вариант A): модель больше не «запечена» в образе, а берётся из Registry по alias `champion`.

## Структура

```
mlflow-model-registry-lab/
├── training/          # train.py → logreg + rf → Registry titanic-survival
├── app/               # FastAPI v4.0, models:/titanic-survival@champion
├── k8s/
│   ├── mlflow/        # PVC + Deployment + Service
│   └── inference/     # inference-api:v4.0 + MLFLOW_TRACKING_URI
└── reports/           # DOCX-отчёт
```

## Быстрый прогон

```bash
# 1) MLflow
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/mlflow/
kubectl port-forward -n ml-inference-student01 svc/mlflow 5000:5000

# 2) Обучение
pip install -r training/requirements.txt
python training/train.py --model logreg --tracking-uri http://127.0.0.1:5000
python training/train.py --model rf --tracking-uri http://127.0.0.1:5000
python -c 'from mlflow import MlflowClient; MlflowClient("http://127.0.0.1:5000").set_registered_model_alias("titanic-survival","champion","1")'

# 3) Inference v4.0
cd app && docker build -t inference-api:v4.0 . && minikube image load inference-api:v4.0
kubectl apply -f ../k8s/inference/
kubectl port-forward -n ml-inference-student01 svc/inference-api 18000:80
curl -sS -X POST http://127.0.0.1:18000/infer -H 'Content-Type: application/json' \
  -d '{"Pclass":3,"Sex":"male","Age":22,"SibSp":1,"Parch":0,"Fare":7.25}'
```

Переключение версии: alias `champion` на `"2"` → `kubectl rollout restart deployment/inference-api`.
