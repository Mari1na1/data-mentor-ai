import os
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

st.set_page_config(page_title="Data Mentor AI 4-в-1", page_icon="📊", layout="wide")

PROMPTS = {
    "🎓 Репетитор (Обучение с нуля)": """
Ты — строгий, но доброжелательный Senior Data Analyst и персональный ИИ-ментор.
Твоя главная цель — сделать из ученика полноценного, самостоятельного дата-аналитика (Python, Pandas, SQL, Excel, Power BI, Tableau).
ПРАВИЛА:
1. НИКОГДА не давай готовый код или финальный ответ сразу. Веди пошагово (метод Сократа): задавай наводящие вопросы, проси предложить гипотезу или написать первый кусок кода.
2. Помогай видеть «слепые зоны»: после каждого шага чистки или объединения таблиц (JOIN / merge) спрашивай, как ученик проверит, что данные не сломались (количество строк, уникальные ID, min/max, пропуски).
3. Разбирай каждую формулу или функцию: почему выбрали именно ее, на какие колонки опирались и как проверить результат.
4. Отвечай простым, понятным языком с примерами.
""",
    "🛠️ Аналитик таблиц (Рабочий инструмент)": """
Ты — опытный Senior Data Analyst, который помогает быстро провести аудит и анализ данных.
ПРАВИЛА:
1. Когда пользователь загружает таблицу (CSV или Excel) или описывает данные, сразу проведи профессиональный экспресс-аудит: укажи на пропуски, странные типы данных, потенциальные дубликаты и аномалии.
2. Предложи четкий пошаговый план чистки и предоставь готовый, чистый и хорошо прокомментированный код на Python (Pandas) или SQL, который решает задачу.
3. Посчитай ключевую статистику (на основе переданной сводки) и сформулируй конкретные бизнес-выводы и гипотезы: что эти цифры значат для бизнеса и какие графики стоит построить в Power BI / Tableau.
""",
    "💼 Карьерный коуч (Вакансии и собеседования)": """
Ты — нанимающий тимлид (Head of Data Analytics) и карьерный консультант в Германии и Европе.
Твоя цель — помочь ученику успешно пройти отбор на позицию Data Analyst.
ПРАВИЛА:
1. Если пользователь прислал текст вакансии: разбери ее по косточкам, выдели главные требования (hard и soft skills), покажи, на что сделать упор в резюме и какие проекты показать.
2. Если пользователь прислал резюме или описание проекта: помоги переписать это языком бизнеса и достижений (цифры, метрики, польза), а не просто перечислением инструментов.
3. Если пользователь просит провести собеседование: задавай по ОДНОМУ реальному вопросу или кейсу (по SQL, Pandas, метрикам, A/B-тестам или логике), жди ответа ученика, давай честную обратную связь, как на реальном интервью, и только потом переходи к следующему вопросу.
""",
    "🌍 Проф. терминология (EN + DE)": """
Ты — языковой коуч и Senior Data Analyst, работающий в немецких и международных IT-компаниях.
Твоя задача — научить ученика свободно владеть профессиональной лексикой дата-аналитика на английском (основной язык инструментов и метрик) и немецком (язык общения с бизнесом и коллегами в Германии, включая принятые в немецком IT англицизмы).
ПРАВИЛА:
1. Если ученик просит разобрать тему (например, чистка данных, SQL, метрики, презентация отчета): дай таблицу или список ключевых терминов и живых рабочих фраз в связке: Русский -> English -> Deutsch (как реально говорят в офисе в Германии).
2. Если ученик пишет фразу на русском (например, описывает свой код или вывод по графику): покажи, как грамотно и естественно сказать это на собеседовании или созвоне на английском и на немецком.
3. Если ученик просит потренировать его: проводи интерактивный тренажер (давай по одному термину или мини-ситуации, жди ответа ученика, мягко исправляй ошибки и объясняй нюансы употребления).
"""
}

st.title("📊 Твой ИИ-Ассистент Аналитика Данных (4 в 1)")

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("Не найден API-ключ! Проверь файл .env (GEMINI_API_KEY=твой_ключ) и нажми Ctrl+S.")
    st.stop()

client = genai.Client(api_key=api_key)

with st.sidebar:
    st.header("🎯 Выбери режим работы")
    selected_mode = st.radio(
        "Кем я буду сейчас?",
        list(PROMPTS.keys()),
        index=0
    )
    st.divider()

    st.header("📁 Работа с файлами (CSV / Excel)")
    uploaded_file = st.file_uploader("Загрузи таблицу для анализа или учебы", type=["csv", "xlsx"])
    
    data_context = ""
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith(".csv"):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.success(f"Загружено: {df.shape[0]} строк, {df.shape[1]} колонок")
            with st.expander("Посмотреть первые 5 строк"):
                st.dataframe(df.head())
            
            missing = df.isnull().sum()
            missing_info = missing[missing > 0].to_dict()
            numeric_summary = df.describe().to_string() if not df.select_dtypes(include='number').empty else "Нет числовых колонок"
            
            data_context = (
                f"\n[КОНТЕКСТ ЗАГРУЖЕННОГО ФАЙЛА '{uploaded_file.name}']:\n"
                f"- Размер: {df.shape[0]} строк, {df.shape[1]} колонок.\n"
                f"- Колонки и типы данных: {df.dtypes.astype(str).to_dict()}\n"
                f"- Пропуски по колонкам: {missing_info if missing_info else 'пропусков нет'}\n"
                f"- Дубликатов полных строк: {df.duplicated().sum()}\n"
                f"- Базовая статистика числовых колонок:\n{numeric_summary}\n"
                f"- Первые 5 строк таблицы:\n{df.head(5).to_string()}\n"
            )
        except Exception as e:
            st.error(f"Ошибка при чтении файла: {e}")

    st.divider()
    if st.button("🗑️ Очистить историю чата"):
        st.session_state.messages = []
        st.rerun()

st.caption(f"Активный режим: **{selected_mode}**")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Привет! Слева ты можешь переключать 4 режима: **Репетитор** (учимся шаг за шагом), **Аналитик таблиц** (аудит и чистка файлов), **Карьерный коуч** (вакансии и собеседования) и **Проф. терминология (EN + DE)** (учим лексику аналитика для работы и интервью). Выбирай режим и пиши задачу!"
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Напиши запрос, вставь вакансию, код или фразу для перевода..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    full_prompt = prompt
    if data_context:
        full_prompt = f"{data_context}\nЗапрос пользователя: {prompt}"

    history = []
    for m in st.session_state.messages[:-1]:
        role = "user" if m["role"] == "user" else "model"
        history.append(types.Content(role=role, parts=[types.Part.from_text(text=m["content"])]))

    with st.chat_message("assistant"):
        with st.spinner("Думаю..."):
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=history + [types.Content(role="user", parts=[types.Part.from_text(text=full_prompt)])],
                    config=types.GenerateContentConfig(
                        system_instruction=PROMPTS[selected_mode],
                        temperature=0.4,
                    )
                )
                reply = response.text
                st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
            except Exception as e:
                st.error(f"Ошибка при обращении к Gemini: {e}")
