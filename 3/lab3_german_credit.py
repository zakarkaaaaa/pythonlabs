"""Лабораторная работа 3. Обработка и анализ данных «German Credit Data».

Скрипт выполняет полный цикл обработки набора данных Statlog (German Credit Data):
1. Загрузку исходных данных из UCI (с локальным кэшированием) и проверку качества.
2. Описательную статистику числовых и частотный анализ категориальных признаков.
3. Кодирование категориальных признаков (OrdinalEncoder + OneHotEncoder).
4. Корреляционный анализ, группировки, статистические тесты и оценку информативности.
5. Построение 6 аналитических графиков (matplotlib, seaborn).
6. Создание реляционной БД SQLite, загрузку данных и выполнение 7 SQL-запросов.
"""

from __future__ import annotations

import sqlite3
import urllib.request
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")  # Безголовый бэкенд для воспроизводимого сохранения графиков

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import make_scorer, recall_score
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

# ---------------------------------------------------------------------------
# Константы, пути и спецификация набора данных UCI German Credit Data
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CHARTS_DIR = BASE_DIR / "charts"
DB_PATH = BASE_DIR / "german_credit.db"

UCI_DATA_URL = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/"
    "statlog/german/german.data"
)
UCI_DOC_URL = (
    "https://archive.ics.uci.edu/ml/machine-learning-databases/"
    "statlog/german/german.doc"
)

COLUMN_NAMES: list[str] = [
    "checking_status",          # A1: Статус расчетного счета
    "duration",                 # A2: Срок кредита (мес.)
    "credit_history",           # A3: Кредитная история
    "purpose",                  # A4: Цель кредита
    "credit_amount",            # A5: Сумма кредита (DM)
    "savings_status",           # A6: Сберегательный счет / облигации
    "employment_duration",      # A7: Стаж на текущем месте работы
    "installment_rate",         # A8: Платеж в % от располагаемого дохода (1..4)
    "personal_status_sex",      # A9: Личный статус и пол
    "other_debtors",            # A10: Созаемщики / поручители
    "residence_since",          # A11: Срок проживания по адресу (лет, 1..4)
    "property",                 # A12: Имущество
    "age",                      # A13: Возраст (лет)
    "other_installment_plans",  # A14: Другие рассрочки / кредиты
    "housing",                  # A15: Тип жилья
    "existing_credits",         # A16: Число действующих кредитов в этом банке
    "job",                      # A17: Квалификация / занятость
    "num_dependents",           # A18: Число иждивенцев
    "telephone",                # A19: Наличие зарегистрированного телефона
    "foreign_worker",           # A20: Иностранный работник
    "credit_risk",              # Целевая переменная: 1 = Good, 2 = Bad
]

NUMERIC_COLS: list[str] = [
    "duration",
    "credit_amount",
    "installment_rate",
    "residence_since",
    "age",
    "existing_credits",
    "num_dependents",
]

CATEGORICAL_COLS: list[str] = [
    "checking_status",
    "credit_history",
    "purpose",
    "savings_status",
    "employment_duration",
    "personal_status_sex",
    "other_debtors",
    "property",
    "other_installment_plans",
    "housing",
    "job",
    "telephone",
    "foreign_worker",
]

# Порядковые признаки с естественной монотонной шкалой
ORDINAL_COLS: list[str] = ["employment_duration", "job"]
ORDINAL_CATEGORIES: list[list[str]] = [
    ["A71", "A72", "A73", "A74", "A75"],
    ["A171", "A172", "A173", "A174"],
]

# Бинарные признаки (кодируются в 0 / 1)
BINARY_COLS: list[str] = ["telephone", "foreign_worker"]
BINARY_CATEGORIES: list[list[str]] = [
    ["A191", "A192"],  # 0 = нет, 1 = есть
    ["A202", "A201"],  # 0 = нет, 1 = да (иностранный работник)
]

# Номинальные и полупорядковые признаки (содержат категорию «нет/неизвестно»)
NOMINAL_COLS: list[str] = [
    "checking_status",
    "credit_history",
    "purpose",
    "savings_status",
    "personal_status_sex",
    "other_debtors",
    "property",
    "other_installment_plans",
    "housing",
]

FEATURE_NAMES_RU: dict[str, str] = {
    "checking_status": "Статус расчетного счета",
    "duration": "Срок кредита (мес.)",
    "credit_history": "Кредитная история",
    "purpose": "Цель кредита",
    "credit_amount": "Сумма кредита (DM)",
    "savings_status": "Сберегательный счет",
    "employment_duration": "Стаж работы",
    "installment_rate": "Доля платежа в доходе",
    "personal_status_sex": "Семейный статус и пол",
    "other_debtors": "Поручители / созаемщики",
    "residence_since": "Срок проживания (лет)",
    "property": "Имущество",
    "age": "Возраст (лет)",
    "other_installment_plans": "Другие рассрочки",
    "housing": "Жилье",
    "existing_credits": "Действующие кредиты",
    "job": "Квалификация",
    "num_dependents": "Число иждивенцев",
    "telephone": "Телефон",
    "foreign_worker": "Иностранный работник",
    "monthly_payment_approx": "Расчетный платеж (DM/мес.)",
    "is_bad_credit": "Недобросовестный заемщик",
}

CATEGORY_LABELS_RU: dict[str, dict[str, str]] = {
    "checking_status": {
        "A11": "< 0 DM (дефицит)",
        "A12": "0–199 DM",
        "A13": ">= 200 DM",
        "A14": "Нет расчетного счета",
    },
    "credit_history": {
        "A30": "Нет кредитов / все погашены",
        "A31": "Все в этом банке погашены",
        "A32": "Текущие погашаются в срок",
        "A33": "Задержки выплат в прошлом",
        "A34": "Критический счет / иные кредиты",
    },
    "purpose": {
        "A40": "Автомобиль (новый)",
        "A41": "Автомобиль (б/у)",
        "A42": "Мебель / оборудование",
        "A43": "Радио / ТВ",
        "A44": "Бытовая техника",
        "A45": "Ремонт",
        "A46": "Образование",
        "A47": "Отпуск",
        "A48": "Переподготовка",
        "A49": "Бизнес",
        "A410": "Прочее",
    },
    "savings_status": {
        "A61": "< 100 DM",
        "A62": "100–499 DM",
        "A63": "500–999 DM",
        "A64": ">= 1000 DM",
        "A65": "Нет счета / неизвестно",
    },
    "employment_duration": {
        "A71": "Безработный",
        "A72": "< 1 года",
        "A73": "1–3 года",
        "A74": "4–6 лет",
        "A75": ">= 7 лет",
    },
    "personal_status_sex": {
        "A91": "Мужчина: разведен",
        "A92": "Женщина: разведена/замужем",
        "A93": "Мужчина: холост",
        "A94": "Мужчина: женат/вдовец",
        "A95": "Женщина: не замужем",
    },
    "other_debtors": {
        "A101": "Нет",
        "A102": "Созаемщик",
        "A103": "Поручитель",
    },
    "property": {
        "A121": "Недвижимость",
        "A122": "Страховка / стройсбережения",
        "A123": "Автомобиль или иное",
        "A124": "Нет имущества / неизвестно",
    },
    "other_installment_plans": {
        "A141": "Банки",
        "A142": "Магазины",
        "A143": "Нет",
    },
    "housing": {
        "A151": "Аренда",
        "A152": "Собственное",
        "A153": "Бесплатное",
    },
    "job": {
        "A171": "Безработный / неквал. нерезидент",
        "A172": "Неквалифицированный резидент",
        "A173": "Квалифицированный специалист",
        "A174": "Руководитель / самозанятый",
    },
    "telephone": {
        "A191": "Нет",
        "A192": "Зарегистрирован",
    },
    "foreign_worker": {
        "A201": "Да",
        "A202": "Нет",
    },
}

# Единая цветовая палитра для всех графиков
COLOR_GOOD = "#2B5B84"
COLOR_BAD = "#C0392B"
COLOR_NEUTRAL = "#34495E"
COLOR_ACCENT = "#D9822B"


# ---------------------------------------------------------------------------
# Этап 1. Загрузка, аудит качества и подготовка данных
# ---------------------------------------------------------------------------

def ensure_dataset_files() -> tuple[Path, Path]:
    """Гарантирует наличие локальных файлов german.data и german.doc."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    data_path = DATA_DIR / "german.data"
    doc_path = DATA_DIR / "german.doc"

    if not data_path.exists():
        urllib.request.urlretrieve(UCI_DATA_URL, data_path)
    if not doc_path.exists():
        urllib.request.urlretrieve(UCI_DOC_URL, doc_path)
    return data_path, doc_path


def load_and_prepare_data() -> tuple[pd.DataFrame, dict[str, Any]]:
    """Загружает датасет, проверяет качество, обрабатывает пропуски и создает признаки."""
    data_path, _ = ensure_dataset_files()

    df = pd.read_csv(
        data_path,
        sep=r"\s+",
        header=None,
        names=COLUMN_NAMES,
    )

    # 1. Проверка пропущенных значений, дубликатов и допустимых кодов
    missing_before = df.isna().sum().to_dict()
    total_missing_before = int(df.isna().sum().sum())
    duplicates_count = int(df.duplicated().sum())

    # Обработка возможных пропусков (медиана для числовых, мода для категориальных)
    for col in NUMERIC_COLS:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].median())
    for col in CATEGORICAL_COLS:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].mode().iloc[0])

    # Проверка корректности категориальных кодов по спецификации UCI
    invalid_codes: dict[str, list[str]] = {}
    unused_spec_codes: dict[str, list[str]] = {}
    for col in CATEGORICAL_COLS:
        valid = set(CATEGORY_LABELS_RU[col].keys())
        observed = set(df[col].unique())
        unexpected = sorted(observed - valid)
        missing_in_sample = sorted(valid - observed)
        if unexpected:
            invalid_codes[col] = unexpected
        if missing_in_sample:
            unused_spec_codes[col] = missing_in_sample

    # Подсчет «скрытых» пропусков (семантические категории «нет/неизвестно»)
    semantic_unknowns = {
        "checking_status (A14 — нет счета)": int((df["checking_status"] == "A14").sum()),
        "savings_status (A65 — нет счета / неизвестно)": int((df["savings_status"] == "A65").sum()),
        "property (A124 — нет имущества / неизвестно)": int((df["property"] == "A124").sum()),
    }

    # 2. Преобразование целевой переменной: 1 (Good) -> 0, 2 (Bad) -> 1
    df["is_bad_credit"] = (df["credit_risk"] == 2).astype(int)
    df["risk_label"] = df["is_bad_credit"].map(
        {0: "Добросовестный", 1: "Недобросовестный"}
    )

    # 3. Расчетные признаки для углубленного анализа
    df["monthly_payment_approx"] = (df["credit_amount"] / df["duration"]).round(2)
    df["age_group"] = pd.cut(
        df["age"],
        bins=[0, 24, 34, 49, 120],
        labels=["18–24", "25–34", "35–49", "50+"],
    ).astype(str)

    # Человекочитаемые столбцы для ключевых категорий (удобно для БД и отчета)
    for col in [
        "checking_status",
        "credit_history",
        "purpose",
        "savings_status",
        "employment_duration",
        "property",
        "housing",
        "job",
    ]:
        df[f"{col}_ru"] = df[col].map(CATEGORY_LABELS_RU[col])

    quality_report = {
        "n_rows": int(len(df)),
        "n_raw_features": len(COLUMN_NAMES) - 1,
        "n_numeric": len(NUMERIC_COLS),
        "n_categorical": len(CATEGORICAL_COLS),
        "missing_before": total_missing_before,
        "missing_after": int(df[COLUMN_NAMES].isna().sum().sum()),
        "missing_by_col": {k: int(v) for k, v in missing_before.items() if v > 0},
        "duplicates_count": duplicates_count,
        "invalid_codes": invalid_codes,
        "unused_spec_codes": unused_spec_codes,
        "semantic_unknowns": semantic_unknowns,
        "target_distribution": {
            "good_count": int((df["is_bad_credit"] == 0).sum()),
            "bad_count": int((df["is_bad_credit"] == 1).sum()),
            "default_rate_pct": round(float(df["is_bad_credit"].mean() * 100), 2),
        },
    }
    return df, quality_report


# ---------------------------------------------------------------------------
# Этап 2. Кодирование категориальных признаков
# ---------------------------------------------------------------------------

def encode_categorical_features(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, ColumnTransformer, dict[str, Any]]:
    """Кодирует признаки через ColumnTransformer (Ordinal + Binary + One-Hot)."""
    preprocessor = ColumnTransformer(
        transformers=[
            ("numeric", "passthrough", NUMERIC_COLS + ["monthly_payment_approx"]),
            (
                "ordinal",
                OrdinalEncoder(categories=ORDINAL_CATEGORIES, dtype=int),
                ORDINAL_COLS,
            ),
            (
                "binary",
                OrdinalEncoder(categories=BINARY_CATEGORIES, dtype=int),
                BINARY_COLS,
            ),
            (
                "nominal",
                OneHotEncoder(sparse_output=False, drop="first", dtype=int),
                NOMINAL_COLS,
            ),
        ],
        verbose_feature_names_out=False,
    )

    feature_cols = (
        NUMERIC_COLS
        + ["monthly_payment_approx"]
        + ORDINAL_COLS
        + BINARY_COLS
        + NOMINAL_COLS
    )
    encoded_array = preprocessor.fit_transform(df[feature_cols])
    encoded_names = list(preprocessor.get_feature_names_out())

    encoded_df = pd.DataFrame(encoded_array, columns=encoded_names, index=df.index)
    encoded_df["is_bad_credit"] = df["is_bad_credit"].to_numpy()

    # Сохраняем закодированный набор для воспроизводимости
    encoded_path = DATA_DIR / "german_credit_encoded.csv"
    encoded_df.to_csv(encoded_path, index=False)

    ohe = preprocessor.named_transformers_["nominal"]
    dropped_categories = {
        col: str(ohe.categories_[i][0]) for i, col in enumerate(NOMINAL_COLS)
    }

    encoding_summary = {
        "input_features": len(feature_cols),
        "output_features": len(encoded_names),
        "numeric_passed": len(NUMERIC_COLS) + 1,
        "ordinal_encoded": ORDINAL_COLS,
        "binary_encoded": BINARY_COLS,
        "onehot_encoded": NOMINAL_COLS,
        "onehot_columns_created": int(len(ohe.get_feature_names_out(NOMINAL_COLS))),
        "dropped_reference_categories": dropped_categories,
        "encoded_csv_path": str(encoded_path),
        "missing_after_encoding": int(encoded_df.isna().sum().sum()),
    }
    return encoded_df, preprocessor, encoding_summary


# ---------------------------------------------------------------------------
# Этап 3. Описательная статистика, распределения и тесты взаимосвязей
# ---------------------------------------------------------------------------

def analyze_numeric_features(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Рассчитывает статистики, выбросы (IQR), нормальность и тест Манна-Уитни."""
    cols = NUMERIC_COLS + ["monthly_payment_approx"]
    results: list[dict[str, Any]] = []

    for col in cols:
        s = df[col]
        q1 = float(s.quantile(0.25))
        median = float(s.median())
        q3 = float(s.quantile(0.75))
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        outliers = int(((s < lower_fence) | (s > upper_fence)).sum())

        shapiro_stat, shapiro_p = stats.shapiro(s)

        good_vals = df.loc[df["is_bad_credit"] == 0, col]
        bad_vals = df.loc[df["is_bad_credit"] == 1, col]
        u_stat, mw_p = stats.mannwhitneyu(good_vals, bad_vals, alternative="two-sided")

        results.append(
            {
                "feature": col,
                "name_ru": FEATURE_NAMES_RU[col],
                "mean": round(float(s.mean()), 2),
                "std": round(float(s.std()), 2),
                "min": round(float(s.min()), 2),
                "q1": round(q1, 2),
                "median": round(median, 2),
                "q3": round(q3, 2),
                "max": round(float(s.max()), 2),
                "iqr": round(iqr, 2),
                "skewness": round(float(s.skew()), 3),
                "kurtosis": round(float(s.kurtosis()), 3),
                "outliers_count": outliers,
                "outliers_pct": round(outliers / len(df) * 100, 1),
                "shapiro_w": round(float(shapiro_stat), 4),
                "shapiro_p": float(shapiro_p),
                "mean_good": round(float(good_vals.mean()), 2),
                "mean_bad": round(float(bad_vals.mean()), 2),
                "median_good": round(float(good_vals.median()), 2),
                "median_bad": round(float(bad_vals.median()), 2),
                "mannwhitney_u": round(float(u_stat), 1),
                "mannwhitney_p": float(mw_p),
            }
        )
    return results


def cramers_v_from_contingency(table: pd.DataFrame) -> tuple[float, float, int, float]:
    """Возвращает (chi2, p_value, dof, cramers_v) для таблицы сопряженности."""
    chi2, p_val, dof, _ = stats.chi2_contingency(table)
    n = float(table.to_numpy().sum())
    min_dim = min(table.shape) - 1
    cramers_v = float(np.sqrt(chi2 / (n * min_dim))) if min_dim > 0 else 0.0
    return float(chi2), float(p_val), int(dof), cramers_v


def analyze_categorical_features(df: pd.DataFrame) -> dict[str, Any]:
    """Частотный анализ, таблицы сопряженности, критерий хи-квадрат и V Крамера."""
    summary_rows: list[dict[str, Any]] = []
    breakdowns: dict[str, list[dict[str, Any]]] = {}

    for col in CATEGORICAL_COLS:
        ct = pd.crosstab(df[col], df["is_bad_credit"])
        chi2, p_val, dof, v_val = cramers_v_from_contingency(ct)

        mode_code = str(df[col].mode().iloc[0])
        mode_count = int((df[col] == mode_code).sum())

        summary_rows.append(
            {
                "feature": col,
                "name_ru": FEATURE_NAMES_RU[col],
                "n_unique": int(df[col].nunique()),
                "mode_code": mode_code,
                "mode_label": CATEGORY_LABELS_RU[col][mode_code],
                "mode_share_pct": round(mode_count / len(df) * 100, 1),
                "chi2": round(chi2, 2),
                "dof": dof,
                "p_value": p_val,
                "cramers_v": round(v_val, 4),
            }
        )

        # Подробная разбивка по категориям
        grp = (
            df.groupby(col, observed=False)
            .agg(
                count=("is_bad_credit", "size"),
                bad_count=("is_bad_credit", "sum"),
                default_rate=("is_bad_credit", "mean"),
                mean_amount=("credit_amount", "mean"),
                mean_duration=("duration", "mean"),
            )
            .reset_index()
        )
        grp["share_pct"] = grp["count"] / len(df) * 100
        grp["default_rate_pct"] = grp["default_rate"] * 100
        grp["label_ru"] = grp[col].map(CATEGORY_LABELS_RU[col])
        grp = grp.sort_values("default_rate_pct", ascending=False)

        breakdowns[col] = [
            {
                "code": str(row[col]),
                "label_ru": str(row["label_ru"]),
                "count": int(row["count"]),
                "share_pct": round(float(row["share_pct"]), 1),
                "bad_count": int(row["bad_count"]),
                "default_rate_pct": round(float(row["default_rate_pct"]), 1),
                "mean_amount": round(float(row["mean_amount"]), 1),
                "mean_duration": round(float(row["mean_duration"]), 1),
            }
            for _, row in grp.iterrows()
        ]

    summary_rows.sort(key=lambda item: item["cramers_v"], reverse=True)
    return {"summary": summary_rows, "breakdowns": breakdowns}


def analyze_correlations_and_groups(df: pd.DataFrame) -> dict[str, Any]:
    """Строит матрицы корреляций (Пирсон, Спирмен) и ключевые группировки."""
    corr_cols = NUMERIC_COLS + ["monthly_payment_approx", "is_bad_credit"]
    pearson_corr = df[corr_cols].corr(method="pearson").round(3)
    spearman_corr = df[corr_cols].corr(method="spearman").round(3)

    # Агрегация по статусу кредитования
    by_risk = (
        df.groupby("risk_label", observed=False)
        .agg(
            count=("credit_amount", "size"),
            mean_amount=("credit_amount", "mean"),
            median_amount=("credit_amount", "median"),
            mean_duration=("duration", "mean"),
            median_duration=("duration", "median"),
            mean_age=("age", "mean"),
            median_age=("age", "median"),
            mean_monthly=("monthly_payment_approx", "mean"),
        )
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )

    # Агрегация по целям кредита
    by_purpose = (
        df.groupby("purpose_ru", observed=False)
        .agg(
            count=("credit_amount", "size"),
            mean_amount=("credit_amount", "mean"),
            median_amount=("credit_amount", "median"),
            mean_duration=("duration", "mean"),
            default_rate_pct=("is_bad_credit", lambda s: s.mean() * 100),
        )
        .round(2)
        .sort_values("count", ascending=False)
        .reset_index()
        .to_dict(orient="records")
    )

    # Агрегация по возрастным группам
    age_order = ["18–24", "25–34", "35–49", "50+"]
    by_age_group = (
        df.groupby("age_group", observed=False)
        .agg(
            count=("credit_amount", "size"),
            mean_amount=("credit_amount", "mean"),
            mean_duration=("duration", "mean"),
            mean_monthly=("monthly_payment_approx", "mean"),
            default_rate_pct=("is_bad_credit", lambda s: s.mean() * 100),
        )
        .reindex(age_order)
        .round(2)
        .reset_index()
        .to_dict(orient="records")
    )

    return {
        "corr_cols": corr_cols,
        "pearson": pearson_corr.to_dict(),
        "spearman": spearman_corr.to_dict(),
        "by_risk": by_risk,
        "by_purpose": by_purpose,
        "by_age_group": by_age_group,
    }


def evaluate_encoded_features(encoded_df: pd.DataFrame) -> dict[str, Any]:
    """Оценивает информативность признаков (Mutual Information) и качество моделей с учетом матрицы затрат UCI."""
    X = encoded_df.drop(columns=["is_bad_credit"])
    y = encoded_df["is_bad_credit"]

    # 1. Взаимная информация (нелинейная зависимость от целевой переменной)
    discrete_mask = [
        col not in (NUMERIC_COLS + ["monthly_payment_approx"]) for col in X.columns
    ]
    mi_scores = mutual_info_classif(
        X, y, discrete_features=discrete_mask, random_state=42
    )
    mi_table = (
        pd.DataFrame({"feature": X.columns, "mi_score": mi_scores})
        .sort_values("mi_score", ascending=False)
        .reset_index(drop=True)
    )

    # 2. Валидация качества закодированного признакового пространства (5-fold CV)
    # Матрица затрат UCI: FN (плохой принят за хорошего) = 5, FP = 1
    def uci_avg_cost(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        fp = int(np.sum((y_true == 0) & (y_pred == 1)))
        fn = int(np.sum((y_true == 1) & (y_pred == 0)))
        return (1 * fp + 5 * fn) / len(y_true)

    cost_scorer = make_scorer(uci_avg_cost, greater_is_better=False)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    models = {
        "Логистическая регрессия (базовая)": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
        "Логистическая регрессия (матрица затрат 5:1)": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000, class_weight={0: 1, 1: 5}, random_state=42
                    ),
                ),
            ]
        ),
        "Случайный лес (RandomForest, сбалансированный)": RandomForestClassifier(
            n_estimators=200,
            max_depth=8,
            class_weight="balanced",
            random_state=42,
        ),
    }

    scoring = {
        "roc_auc": "roc_auc",
        "recall_bad": make_scorer(recall_score, pos_label=1),
        "neg_uci_cost": cost_scorer,
    }

    cv_results: list[dict[str, Any]] = []
    for name, model in models.items():
        scores = cross_validate(model, X, y, cv=cv, scoring=scoring)
        cv_results.append(
            {
                "model": name,
                "roc_auc_mean": round(float(scores["test_roc_auc"].mean()), 4),
                "roc_auc_std": round(float(scores["test_roc_auc"].std()), 4),
                "recall_bad_mean": round(float(scores["test_recall_bad"].mean()), 4),
                "uci_cost_mean": round(float(-scores["test_neg_uci_cost"].mean()), 4),
            }
        )

    return {
        "top_mutual_info": [
            {"feature": str(r["feature"]), "mi_score": round(float(r["mi_score"]), 4)}
            for _, r in mi_table.head(15).iterrows()
        ],
        "cv_models": cv_results,
    }


# ---------------------------------------------------------------------------
# Этап 4. Визуализация данных (6 графиков в 300 DPI)
# ---------------------------------------------------------------------------

def _configure_plot_style() -> None:
    """Настраивает единый стиль графиков matplotlib/seaborn."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "figure.titlesize": 14,
            "figure.titleweight": "bold",
            "axes.edgecolor": "#CCCCCC",
            "grid.alpha": 0.45,
        }
    )


def build_visualizations(
    df: pd.DataFrame,
    numeric_stats: list[dict[str, Any]],
    cat_results: dict[str, Any],
    ml_results: dict[str, Any],
) -> list[str]:
    """Строит и сохраняет 6 графиков для отчета."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    _configure_plot_style()
    saved_paths: list[str] = []

    # 1. Гистограммы с KDE-кривыми для ключевых числовых признаков
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.2))
    hist_cols = ["duration", "credit_amount", "age", "monthly_payment_approx"]
    for ax, col in zip(axes.flat, hist_cols):
        sns.histplot(
            data=df,
            x=col,
            kde=True,
            bins=24,
            color=COLOR_GOOD,
            edgecolor="white",
            alpha=0.75,
            ax=ax,
        )
        mean_val = df[col].mean()
        med_val = df[col].median()
        ax.axvline(mean_val, color=COLOR_BAD, linestyle="--", linewidth=1.6,
                   label=f"Среднее: {mean_val:.1f}")
        ax.axvline(med_val, color=COLOR_ACCENT, linestyle="-", linewidth=1.8,
                   label=f"Медиана: {med_val:.1f}")
        ax.set_title(FEATURE_NAMES_RU[col])
        ax.set_xlabel(FEATURE_NAMES_RU[col])
        ax.set_ylabel("Количество заявок")
        ax.legend(frameon=True, facecolor="white")
    fig.suptitle("Распределение ключевых числовых признаков (гистограммы и KDE)", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    p1 = CHARTS_DIR / "01_numeric_distributions.png"
    fig.savefig(p1, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(str(p1))

    # 2. Boxplot-ы числовых признаков в разрезе статуса заемщика
    # Используется современный API Matplotlib 3.11 (orientation="vertical") без устаревшего vert=True
    stats_by_col = {item["feature"]: item for item in numeric_stats}
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.2))
    risk_order = ["Добросовестный", "Недобросовестный"]
    risk_colors = [COLOR_GOOD, COLOR_BAD]
    for ax, col in zip(axes.flat, hist_cols):
        groups = [
            df.loc[df["risk_label"] == lbl, col].to_numpy() for lbl in risk_order
        ]
        bp = ax.boxplot(
            groups,
            tick_labels=risk_order,
            orientation="vertical",
            widths=0.50,
            patch_artist=True,
            flierprops={"marker": "o", "markersize": 4, "alpha": 0.6, "markeredgecolor": "#555555"},
            medianprops={"color": "white", "linewidth": 2.0},
            whiskerprops={"color": "#444444", "linewidth": 1.2},
            capprops={"color": "#444444", "linewidth": 1.2},
        )
        for patch, color in zip(bp["boxes"], risk_colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.85)
            patch.set_edgecolor("#333333")

        p_val = stats_by_col[col]["mannwhitney_p"]
        p_text = "p < 0,001" if p_val < 0.001 else f"p = {p_val:.3f}".replace(".", ",")
        ax.set_title(f"{FEATURE_NAMES_RU[col]} (Манна-Уитни: {p_text})")
        ax.set_ylabel(FEATURE_NAMES_RU[col])
    fig.suptitle("Сравнение распределений числовых признаков по статусу заемщика", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    p2 = CHARTS_DIR / "02_numeric_boxplots_by_risk.png"
    fig.savefig(p2, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(str(p2))

    # 3. Тепловая карта корреляций (Пирсон и Спирмен)
    corr_cols = NUMERIC_COLS + ["monthly_payment_approx", "is_bad_credit"]
    short_labels = [
        "Срок",
        "Сумма",
        "Доля платежа",
        "Проживание",
        "Возраст",
        "Кредиты",
        "Иждивенцы",
        "Платеж/мес.",
        "Риск (Bad)",
    ]
    corr_pearson = df[corr_cols].corr(method="pearson")
    corr_spearman = df[corr_cols].corr(method="spearman")
    mask = np.triu(np.ones_like(corr_pearson, dtype=bool), k=1)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8))
    for ax, matrix, title in [
        (axes[0], corr_pearson, "Корреляция Пирсона (линейная)"),
        (axes[1], corr_spearman, "Корреляция Спирмена (ранговая)"),
    ]:
        sns.heatmap(
            matrix,
            mask=mask,
            annot=True,
            fmt=".2f",
            cmap="RdBu_r",
            vmin=-1,
            vmax=1,
            center=0,
            square=True,
            linewidths=0.6,
            cbar_kws={"shrink": 0.78},
            xticklabels=short_labels,
            yticklabels=short_labels,
            ax=ax,
        )
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=35)
    fig.suptitle("Корреляционные матрицы числовых признаков и целевого риска", y=1.01)
    fig.tight_layout()
    p3 = CHARTS_DIR / "03_correlation_heatmap.png"
    fig.savefig(p3, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(str(p3))

    # 4. Столбчатые диаграммы доли дефолта по 4 ключевым категориальным признакам
    baseline_rate = float(df["is_bad_credit"].mean() * 100)
    top_cat_cols = ["checking_status", "credit_history", "savings_status", "purpose"]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2))
    for ax, col in zip(axes.flat, top_cat_cols):
        rows = cat_results["breakdowns"][col]
        plot_df = pd.DataFrame(rows).sort_values("default_rate_pct", ascending=True)
        bar_colors = [
            COLOR_BAD if v >= baseline_rate else COLOR_GOOD
            for v in plot_df["default_rate_pct"]
        ]
        bars = ax.barh(
            plot_df["label_ru"],
            plot_df["default_rate_pct"],
            color=bar_colors,
            alpha=0.88,
            edgecolor="white",
        )
        ax.axvline(
            baseline_rate,
            color=COLOR_NEUTRAL,
            linestyle="--",
            linewidth=1.3,
            label=f"Среднее ({baseline_rate:.0f}%)",
        )
        for bar, (_, r) in zip(bars, plot_df.iterrows()):
            w = bar.get_width()
            ax.text(
                w + 1.0,
                bar.get_y() + bar.get_height() / 2,
                f"{w:.1f}% (n={int(r['count'])})",
                va="center",
                fontsize=8.2,
                color="#222222",
                bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8, "pad": 0.8},
            )
        ax.set_xlim(0, max(plot_df["default_rate_pct"]) + 20)
        ax.set_title(FEATURE_NAMES_RU[col])
        ax.set_xlabel("Доля недобросовестных заемщиков, %")
        ax.legend(loc="lower right", frameon=True, facecolor="white")
    fig.suptitle("Доля недобросовестных заемщиков по ключевым категориальным признакам", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    p4 = CHARTS_DIR / "04_categorical_default_rates.png"
    fig.savefig(p4, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(str(p4))

    # 5. Диаграмма рассеяния: сумма кредита vs срок кредитования
    r_val = df["duration"].corr(df["credit_amount"], method="pearson")
    rho_val = df["duration"].corr(df["credit_amount"], method="spearman")
    fig, ax = plt.subplots(figsize=(10.5, 6.2))
    for label, color, marker in [
        ("Добросовестный", COLOR_GOOD, "o"),
        ("Недобросовестный", COLOR_BAD, "^"),
    ]:
        sub = df[df["risk_label"] == label]
        ax.scatter(
            sub["duration"],
            sub["credit_amount"],
            c=color,
            marker=marker,
            alpha=0.62,
            s=36,
            edgecolors="white",
            linewidths=0.4,
            label=f"{label} (n={len(sub)})",
        )
        # Линия линейного тренда по группе
        slope, intercept = np.polyfit(sub["duration"], sub["credit_amount"], 1)
        xs = np.linspace(sub["duration"].min(), sub["duration"].max(), 100)
        ax.plot(xs, slope * xs + intercept, color=color, linewidth=2.0, linestyle="-")

    ax.text(
        0.02,
        0.95,
        f"Пирсон r = {r_val:.3f}\nСпирмен ρ = {rho_val:.3f}",
        transform=ax.transAxes,
        va="top",
        bbox={"boxstyle": "round,pad=0.4", "facecolor": "white", "edgecolor": "#BBBBBB"},
        fontsize=9.5,
    )
    ax.set_title("Зависимость суммы кредита от срока кредитования по статусу заемщика")
    ax.set_xlabel("Срок кредита, мес.")
    ax.set_ylabel("Сумма кредита, DM")
    ax.legend(loc="lower right", frameon=True, facecolor="white")
    fig.tight_layout()
    p5 = CHARTS_DIR / "05_amount_vs_duration_scatter.png"
    fig.savefig(p5, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(str(p5))

    # 6. Сводная оценка значимости признаков (V Крамера и Взаимная информация)
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.8))

    # Левая панель: V Крамера для всех 13 категориальных признаков
    cv_df = pd.DataFrame(cat_results["summary"]).sort_values("cramers_v", ascending=True)
    bar_cols_v = [
        COLOR_BAD if p < 0.05 else "#95A5A6" for p in cv_df["p_value"]
    ]
    bars_v = axes[0].barh(cv_df["name_ru"], cv_df["cramers_v"], color=bar_cols_v, alpha=0.88)
    for bar, (_, r) in zip(bars_v, cv_df.iterrows()):
        sig = "*" if r["p_value"] < 0.05 else ""
        axes[0].text(
            bar.get_width() + 0.005,
            bar.get_y() + bar.get_height() / 2,
            f"{r['cramers_v']:.3f}{sig}",
            va="center",
            fontsize=8.5,
        )
    axes[0].set_xlim(0, cv_df["cramers_v"].max() + 0.065)
    axes[0].set_title("V Крамера категориальных признаков (* p < 0,05)")
    axes[0].set_xlabel("Коэффициент V Крамера")

    # Правая панель: Топ-12 закодированных признаков по взаимной информации
    mi_df = pd.DataFrame(ml_results["top_mutual_info"][:12]).sort_values(
        "mi_score", ascending=True
    )
    bars_mi = axes[1].barh(mi_df["feature"], mi_df["mi_score"], color=COLOR_GOOD, alpha=0.88)
    for bar, (_, r) in zip(bars_mi, mi_df.iterrows()):
        axes[1].text(
            bar.get_width() + 0.0015,
            bar.get_y() + bar.get_height() / 2,
            f"{r['mi_score']:.4f}",
            va="center",
            fontsize=8.5,
        )
    axes[1].set_xlim(0, mi_df["mi_score"].max() + 0.015)
    axes[1].set_title("Топ-12 закодированных признаков (Mutual Information)")
    axes[1].set_xlabel("Взаимная информация, нат")

    fig.suptitle("Информативность признаков в отношении кредитного риска", y=0.99)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    p6 = CHARTS_DIR / "06_feature_importance.png"
    fig.savefig(p6, dpi=300, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(str(p6))

    return saved_paths


# ---------------------------------------------------------------------------
# Этап 5. Работа с базой данных SQLite и выполнение SQL-запросов
# ---------------------------------------------------------------------------

SQL_QUERIES: list[dict[str, str]] = [
    {
        "id": "Q1",
        "title": "Топ-10 крупнейших кредитов недобросовестных заемщиков (выборка, JOIN, сортировка)",
        "sql": """
SELECT
    c.client_id,
    p.purpose_name_ru AS purpose_name,
    c.credit_amount,
    c.duration,
    ROUND(c.monthly_payment_approx, 1) AS monthly_payment,
    c.age,
    c.checking_status_ru AS checking_status
FROM credit_applications c
JOIN purpose_ref p ON c.purpose = p.purpose_code
WHERE c.is_bad_credit = 1
ORDER BY c.credit_amount DESC
LIMIT 10;
""".strip(),
    },
    {
        "id": "Q2",
        "title": "Сравнение портфеля высокорисковых долгосрочных кредитов (фильтрация по нескольким условиям)",
        "sql": """
SELECT
    CASE
        WHEN duration >= 36 AND credit_amount >= 5000 THEN 'Долгосрочные крупные (>=36 мес., >=5000 DM)'
        WHEN duration >= 36 THEN 'Долгосрочные (<5000 DM)'
        WHEN credit_amount >= 5000 THEN 'Крупные (<36 мес.)'
        ELSE 'Стандартные (<36 мес., <5000 DM)'
    END AS segment,
    COUNT(*) AS total_loans,
    SUM(is_bad_credit) AS bad_loans,
    ROUND(AVG(is_bad_credit) * 100.0, 1) AS default_rate_pct,
    ROUND(AVG(credit_amount), 1) AS avg_amount,
    ROUND(AVG(duration), 1) AS avg_duration
FROM credit_applications
GROUP BY segment
ORDER BY default_rate_pct DESC;
""".strip(),
    },
    {
        "id": "Q3",
        "title": "Агрегатная статистика по целям кредитования (JOIN, GROUP BY, агрегатные функции)",
        "sql": """
SELECT
    p.purpose_name_ru AS purpose_name,
    COUNT(*) AS loan_count,
    ROUND(AVG(c.credit_amount), 1) AS avg_amount,
    MIN(c.credit_amount) AS min_amount,
    MAX(c.credit_amount) AS max_amount,
    ROUND(AVG(c.duration), 1) AS avg_duration,
    ROUND(AVG(c.is_bad_credit) * 100.0, 1) AS default_rate_pct
FROM credit_applications c
JOIN purpose_ref p ON c.purpose = p.purpose_code
GROUP BY p.purpose_name_ru
ORDER BY loan_count DESC;
""".strip(),
    },
    {
        "id": "Q4",
        "title": "Проблемные цели кредитования с объемом >= 40 заявок и риском > 30% (GROUP BY + HAVING)",
        "sql": """
SELECT
    p.purpose_name_ru AS purpose_name,
    COUNT(*) AS loan_count,
    SUM(c.is_bad_credit) AS bad_count,
    ROUND(AVG(c.is_bad_credit) * 100.0, 1) AS default_rate_pct,
    ROUND(AVG(c.credit_amount), 1) AS avg_amount,
    SUM(CASE WHEN c.is_bad_credit = 1 THEN c.credit_amount ELSE 0 END) AS bad_volume_dm
FROM credit_applications c
JOIN purpose_ref p ON c.purpose = p.purpose_code
GROUP BY p.purpose_name_ru
HAVING COUNT(*) >= 40 AND AVG(c.is_bad_credit) > 0.30
ORDER BY default_rate_pct DESC;
""".strip(),
    },
    {
        "id": "Q5",
        "title": "Профиль риска по комбинации расчетного и сберегательного счетов (двойная группировка + HAVING)",
        "sql": """
SELECT
    checking_status_ru AS checking_status,
    savings_status_ru AS savings_status,
    COUNT(*) AS client_count,
    ROUND(AVG(credit_amount), 1) AS avg_amount,
    ROUND(AVG(is_bad_credit) * 100.0, 1) AS default_rate_pct
FROM credit_applications
GROUP BY checking_status_ru, savings_status_ru
HAVING COUNT(*) >= 25
ORDER BY default_rate_pct DESC;
""".strip(),
    },
    {
        "id": "Q6",
        "title": "Возрастная сегментация заемщиков (CASE WHEN, агрегирование)",
        "sql": """
SELECT
    CASE
        WHEN age < 25 THEN '18–24 года'
        WHEN age BETWEEN 25 AND 34 THEN '25–34 года'
        WHEN age BETWEEN 35 AND 49 THEN '35–49 лет'
        ELSE '50 лет и старше'
    END AS age_segment,
    COUNT(*) AS clients,
    ROUND(AVG(credit_amount), 1) AS avg_amount,
    ROUND(AVG(duration), 1) AS avg_duration,
    ROUND(AVG(monthly_payment_approx), 1) AS avg_monthly_payment,
    ROUND(AVG(is_bad_credit) * 100.0, 1) AS default_rate_pct
FROM credit_applications
GROUP BY age_segment
ORDER BY MIN(age);
""".strip(),
    },
    {
        "id": "Q7",
        "title": "Кредиты выше и ниже средней суммы по своей цели (CTE и оконная функция AVG OVER)",
        "sql": """
WITH purpose_benchmarks AS (
    SELECT
        client_id,
        purpose,
        credit_amount,
        duration,
        is_bad_credit,
        AVG(credit_amount) OVER (PARTITION BY purpose) AS purpose_avg_amount
    FROM credit_applications
)
SELECT
    CASE
        WHEN credit_amount > purpose_avg_amount THEN 'Выше среднего по цели'
        ELSE 'Ниже или равно среднему по цели'
    END AS amount_vs_purpose_avg,
    COUNT(*) AS loans,
    ROUND(AVG(credit_amount), 1) AS avg_amount,
    ROUND(AVG(duration), 1) AS avg_duration,
    ROUND(AVG(is_bad_credit) * 100.0, 1) AS default_rate_pct
FROM purpose_benchmarks
GROUP BY amount_vs_purpose_avg
ORDER BY default_rate_pct DESC;
""".strip(),
    },
]


def build_sqlite_and_run_queries(df: pd.DataFrame) -> dict[str, Any]:
    """Создает БД SQLite, загружает данные и выполняет аналитические SQL-запросы."""
    if DB_PATH.exists():
        DB_PATH.unlink()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")

        # Создание справочника целей кредитования
        conn.execute(
            """
            CREATE TABLE purpose_ref (
                purpose_code TEXT PRIMARY KEY,
                purpose_name_ru TEXT NOT NULL
            );
            """
        )

        # Создание основной таблицы кредитных заявок с ограничениями целостности
        conn.execute(
            """
            CREATE TABLE credit_applications (
                client_id INTEGER PRIMARY KEY,
                checking_status TEXT NOT NULL,
                checking_status_ru TEXT NOT NULL,
                duration INTEGER NOT NULL CHECK(duration > 0),
                credit_history TEXT NOT NULL,
                credit_history_ru TEXT NOT NULL,
                purpose TEXT NOT NULL,
                credit_amount INTEGER NOT NULL CHECK(credit_amount > 0),
                savings_status TEXT NOT NULL,
                savings_status_ru TEXT NOT NULL,
                employment_duration TEXT NOT NULL,
                employment_duration_ru TEXT NOT NULL,
                installment_rate INTEGER NOT NULL,
                personal_status_sex TEXT NOT NULL,
                other_debtors TEXT NOT NULL,
                residence_since INTEGER NOT NULL,
                property TEXT NOT NULL,
                property_ru TEXT NOT NULL,
                age INTEGER NOT NULL CHECK(age > 0),
                other_installment_plans TEXT NOT NULL,
                housing TEXT NOT NULL,
                housing_ru TEXT NOT NULL,
                existing_credits INTEGER NOT NULL,
                job TEXT NOT NULL,
                job_ru TEXT NOT NULL,
                num_dependents INTEGER NOT NULL,
                telephone TEXT NOT NULL,
                foreign_worker TEXT NOT NULL,
                monthly_payment_approx REAL NOT NULL,
                is_bad_credit INTEGER NOT NULL CHECK(is_bad_credit IN (0, 1)),
                FOREIGN KEY (purpose) REFERENCES purpose_ref(purpose_code)
            );
            """
        )

        # Заполнение справочника целей
        purpose_rows = list(CATEGORY_LABELS_RU["purpose"].items())
        conn.executemany(
            "INSERT INTO purpose_ref (purpose_code, purpose_name_ru) VALUES (?, ?);",
            purpose_rows,
        )

        # Параметризованная пакетная вставка обработанных данных
        insert_cols = [
            "checking_status",
            "checking_status_ru",
            "duration",
            "credit_history",
            "credit_history_ru",
            "purpose",
            "credit_amount",
            "savings_status",
            "savings_status_ru",
            "employment_duration",
            "employment_duration_ru",
            "installment_rate",
            "personal_status_sex",
            "other_debtors",
            "residence_since",
            "property",
            "property_ru",
            "age",
            "other_installment_plans",
            "housing",
            "housing_ru",
            "existing_credits",
            "job",
            "job_ru",
            "num_dependents",
            "telephone",
            "foreign_worker",
            "monthly_payment_approx",
            "is_bad_credit",
        ]
        placeholders = ", ".join(["?"] * (len(insert_cols) + 1))
        col_list_sql = ", ".join(["client_id"] + insert_cols)

        records = [
            (idx + 1, *[row[c] for c in insert_cols])
            for idx, (_, row) in enumerate(df.iterrows())
        ]
        conn.executemany(
            f"INSERT INTO credit_applications ({col_list_sql}) VALUES ({placeholders});",
            records,
        )

        # Индексы для ускорения фильтрации и агрегации
        conn.execute("CREATE INDEX idx_credit_purpose ON credit_applications(purpose);")
        conn.execute("CREATE INDEX idx_credit_risk ON credit_applications(is_bad_credit);")
        conn.execute(
            "CREATE INDEX idx_credit_checking ON credit_applications(checking_status);"
        )
        conn.commit()

        # Проверка числа загруженных записей
        row_count = int(
            conn.execute("SELECT COUNT(*) FROM credit_applications;").fetchone()[0]
        )

        # Выполнение аналитических SQL-запросов
        query_outputs: list[dict[str, Any]] = []
        for q in SQL_QUERIES:
            q_df = pd.read_sql_query(q["sql"], conn)
            query_outputs.append(
                {
                    "id": q["id"],
                    "title": q["title"],
                    "sql": q["sql"],
                    "columns": list(q_df.columns),
                    "rows": q_df.to_dict(orient="records"),
                }
            )

    return {
        "db_path": str(DB_PATH),
        "tables": ["purpose_ref", "credit_applications"],
        "purpose_ref_rows": len(purpose_rows),
        "credit_applications_rows": row_count,
        "queries": query_outputs,
    }


# ---------------------------------------------------------------------------
# Главная функция запуска полного конвейера
# ---------------------------------------------------------------------------

def run_pipeline() -> dict[str, Any]:
    """Выполняет все этапы лабораторной работы и возвращает словарь результатов."""
    print("=== ЭТАП 1. Загрузка и подготовка данных ===")
    df, quality_report = load_and_prepare_data()
    print(
        f"Загружено строк: {quality_report['n_rows']}, "
        f"признаков: {quality_report['n_raw_features']} "
        f"(числовых: {quality_report['n_numeric']}, "
        f"категориальных: {quality_report['n_categorical']})."
    )
    print(
        f"Пропуски: {quality_report['missing_before']}, "
        f"дубликаты: {quality_report['duplicates_count']}, "
        f"доля недобросовестных: {quality_report['target_distribution']['default_rate_pct']}%."
    )

    print("\n=== ЭТАП 2. Кодирование категориальных признаков ===")
    encoded_df, _, encoding_summary = encode_categorical_features(df)
    print(
        f"Закодировано признаков: {encoding_summary['input_features']} -> "
        f"{encoding_summary['output_features']} числовых столбцов "
        f"(сохранено в {encoding_summary['encoded_csv_path']})."
    )

    print("\n=== ЭТАП 3. Статистический анализ и взаимосвязи ===")
    numeric_stats = analyze_numeric_features(df)
    cat_results = analyze_categorical_features(df)
    corr_and_groups = analyze_correlations_and_groups(df)
    ml_results = evaluate_encoded_features(encoded_df)

    print("Основные числовые статистики:")
    print(
        pd.DataFrame(numeric_stats)[
            ["feature", "mean", "median", "std", "skewness", "outliers_count", "mannwhitney_p"]
        ].to_string(index=False)
    )
    print("\nТоп-5 категориальных признаков по V Крамера:")
    print(
        pd.DataFrame(cat_results["summary"][:5])[
            ["feature", "chi2", "p_value", "cramers_v"]
        ].to_string(index=False)
    )
    print("\nКросс-валидация моделей на закодированных признаках (5-fold Stratified CV):")
    print(pd.DataFrame(ml_results["cv_models"]).to_string(index=False))

    print("\n=== ЭТАП 4. Построение графиков ===")
    chart_paths = build_visualizations(df, numeric_stats, cat_results, ml_results)
    for path in chart_paths:
        print(f"  Сохранен график: {path}")

    print("\n=== ЭТАП 5. Работа с базой данных SQLite ===")
    sqlite_results = build_sqlite_and_run_queries(df)
    print(
        f"Создана БД {sqlite_results['db_path']}: "
        f"таблица credit_applications ({sqlite_results['credit_applications_rows']} строк), "
        f"справочник purpose_ref ({sqlite_results['purpose_ref_rows']} строк)."
    )
    for q in sqlite_results["queries"]:
        print(f"\n--- {q['id']}: {q['title']} ---")
        print(pd.DataFrame(q["rows"]).to_string(index=False))

    return {
        "quality": quality_report,
        "encoding": encoding_summary,
        "numeric_stats": numeric_stats,
        "categorical": cat_results,
        "correlations_and_groups": corr_and_groups,
        "ml_evaluation": ml_results,
        "charts": chart_paths,
        "sqlite": sqlite_results,
    }


if __name__ == "__main__":
    run_pipeline()
