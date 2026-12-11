#!/usr/bin/env python3
"""Сборка компактного DOCX-отчёта Lab-07 (MLflow Model Registry)."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
SHOT = ROOT / "artifacts" / "report_shots"
OUT = ROOT / "reports"
FIO = "Сажин С М"
GROUP = "ОЕЯ-П-ПИ-25.02"


def title_page(doc: Document) -> None:
    for line in (
        "Министерство науки и высшего образования РФ",
        "Тюменский государственный университет",
        "",
        "ОТЧЁТ",
        "по практическому занятию",
        "",
        "Лабораторная работа 7. Model Registry в MLflow",
    ):
        p = doc.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if line == "ОТЧЁТ":
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(16)
    info = doc.add_paragraph()
    info.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    info.add_run(
        f"Выполнил(а): {FIO}\nГруппа: {GROUP}\n"
        "Вариант: A (LogisticRegression → RandomForest)\n"
    )
    city = doc.add_paragraph("Тюмень, 2026")
    city.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()


def h(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(text, level=level)


def p(doc: Document, text: str) -> None:
    para = doc.add_paragraph(text)
    para.paragraph_format.space_after = Pt(6)
    for run in para.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)


def bullet(doc: Document, text: str) -> None:
    para = doc.add_paragraph(text, style="List Bullet")
    for run in para.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)


def caption(doc: Document, text: str) -> None:
    para = doc.add_paragraph(text)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(10)
    for run in para.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        run.italic = True


def pic(doc: Document, name: str, cap: str, width_cm: float = 15.5) -> None:
    path = SHOT / name
    if not path.exists():
        p(doc, f"[нет файла {name}]")
        return
    doc.add_picture(str(path), width=Cm(width_cm))
    caption(doc, cap)


def main() -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(1.5)

    title_page(doc)

    h(doc, "1. Цель работы")
    p(
        doc,
        "Заменить «запечённую» в Docker-образе модель (lab-06, этап 3) на версионируемый "
        "артефакт MLflow Model Registry и научиться переключать версии через alias champion "
        "без пересборки образа и без kubectl rollout undo.",
    )

    h(doc, "2. Окружение")
    bullet(doc, "Кластер: minikube (Docker, CNI bridge), namespace ml-inference-student01.")
    bullet(doc, "MLflow 2.17.2: SQLite + artifacts на PVC, Service ClusterIP, port-forward :5000.")
    bullet(doc, "Inference: образ inference-api:v4.0 без model.pkl, URI models:/titanic-survival@champion.")
    bullet(doc, "Вариант A: v1 = LogisticRegression, v2 = RandomForest.")

    h(doc, "3. Обучение и эксперимент в MLflow")
    p(
        doc,
        "Скрипт training/train.py логирует params/metrics и регистрирует модель titanic-survival. "
        "Два run’а: logreg (v1) и rf (v2).",
    )
    pic(doc, "s05_ui_runs.png", "Рис. 1. Эксперимент titanic-survival: run’ы logreg и rf")

    h(doc, "4. Model Registry и alias champion")
    p(
        doc,
        "В Registry две версии модели. Alias champion назначен на версию 1 "
        "(затем переключался на 2 и обратно).",
    )
    pic(doc, "s06_ui_registry.png", "Рис. 2. Registry: две версии, @champion на Version 1")

    h(doc, "5. Сравнение метрик версий")
    p(
        doc,
        "Сравнение run’ов в UI. Метрики на тесте: "
        "logreg — accuracy≈0.804, roc_auc≈0.852, f1≈0.737; "
        "rf — accuracy≈0.777, roc_auc≈0.837, f1≈0.672.",
    )
    pic(doc, "s07_ui_compare.png", "Рис. 3. Compare runs: параметры и accuracy logreg vs rf")

    h(doc, "6. Inference v4.0 из Registry")
    p(
        doc,
        "В app/main.py загрузка models:/titanic-survival@champion. "
        "В Dockerfile нет COPY model.pkl. Deployment с MLFLOW_TRACKING_URI=http://mlflow:5000.",
    )
    pic(doc, "s01_deploy_v4.png", "Рис. 4. Поды Running; в образе v4.0 нет model.pkl")

    h(doc, "7. Переключение champion и ответы /infer")
    p(
        doc,
        "Один и тот же пассажир до и после смены alias. Образ не пересобирался — "
        "только set_registered_model_alias + rollout restart.",
    )
    bullet(doc, "champion=v1 (logreg): male 3кл → p≈0.097; female 1кл → p≈0.947.")
    bullet(doc, "champion=v2 (rf): male 3кл → p≈0.123; female 1кл → p≈0.963.")
    bullet(doc, "Возврат champion на v1 снова меняет ответы без rollout undo.")
    pic(doc, "s04_infer_before_after.png", "Рис. 5. /infer до и после переключения champion")

    h(doc, "8. Выводы")
    bullet(doc, "Модель вынесена из образа в Model Registry; v4.0 грузит @champion.")
    bullet(doc, "Смена архитектуры = новая версия Registry + alias, без docker build.")
    bullet(doc, "Откат — переназначение champion, а не kubectl rollout undo.")

    h(doc, "9. Репозиторий")
    p(
        doc,
        "Исходники mlflow-model-registry-lab/ (training, app, k8s) и этот отчёт — "
        "в архиве для сдачи на сайте проекта. Ссылку на личный GitHub/GitLab укажите при сдаче.",
    )

    out = OUT / "Отчет_Lab07_MLflow_Model_Registry.docx"
    doc.save(out)
    print(out)
    return out


if __name__ == "__main__":
    main()
