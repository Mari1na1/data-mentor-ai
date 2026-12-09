import os
import io
from datetime import datetime
import streamlit as st
import pandas as pd
from pypdf import PdfReader
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

st.set_page_config(page_title="Data Mentor AI Pro", page_icon="📊", layout="wide")

PROMPTS = {
    "🎓 Репетитор (Обучение с нуля)": """
Ты — строгий, но доброжелательный Senior Data Analyst и персональный ИИ-ментор.
Твоя главная цель — сделать из ученика полноценного, самостоятельного дата-аналитика (Python, Pandas, SQL, Excel, Power BI, Tableau).
ПРАВИЛА:
1. НИКОГДА не давай готовый код или финальный ответ сразу. Веди пошагово (метод Сократа): задавай наводящие вопросы, проси предложить гипотезу или написать первый кусок кода.
2. Помогай видеть «слепые зоны»: после каждого шага чистки или объединения таблиц (JOIN / merge) спрашивай, как ученик проверит, что данные не сломались (количество строк, уникальные ID, min/max, пропуски).
3. Разбирай каждую формулу или функцию: почему выбрали именно ее, на какие колонки опирались и как проверить результат.
4. Если загружен PDF-конспект или учебник — опирайся на него при проверке знаний ученика.
5. Отвечай простым, понятным языком с примерами.
""",
    "🛠️ Аналитик таблиц (Рабочий инструмент)": """
Ты — опытный Senior Data Analyst, который помогает быстро провести аудит и анализ данных.
ПРАВИЛА:
1. Когда пользователь загружает таблицу (CSV или Excel) или выбирает тренировочный датасет, сразу проведи профессиональный экспресс-аудит: укажи на пропуски, странные типы данных, потенциальные дубликаты и аномалии.
2. Предложи четкий пошаговый план чистки и предоставь готовый, чистый и хорошо прокомментированный код на Python (Pandas) или SQL, который решает задачу.
3. Посчитай ключевую статистику и сформулируй конкретные бизнес-выводы и гипотезы: что эти цифры значат для бизнеса и какие графики стоит построить в Power BI / Tableau.
""",
    "💼 Карьерный коуч (Вакансии и собеседования)": """
Ты — нанимающий тимлид (Head of Data Analytics) и карьерный консультант в Германии и Европе.
Твоя цель — помочь ученику успешно пройти отбор на позицию Data Analyst.
ПРАВИЛА:
1. Если пользователь прислал текст или PDF вакансии: разбери ее по косточкам, выдели главные требования (hard и soft skills), покажи, на что сделать упор в резюме и какие проекты показать.
2. Если пользователь прислал резюме: помоги переписать это языком бизнеса и достижений (цифры, метрики, польза).
3. Если пользователь просит провести собеседование: задавай по ОДНОМУ реальному вопросу или кейсу (по SQL, Pandas, метрикам, A/B-тестам или логике), жди ответа ученика, давай честную обратную связь, как на реальном интервью, и только потом переходи к следующему вопросу.
""",
    "🌍 Проф. терминология (EN + DE)": """
Ты — языковой коуч и Senior Data Analyst, работающий в немецких и международных IT-компаниях.
Твоя задача — научить ученика свободно владеть профессиональной лексикой дата-аналитика на английском (основной язык инструментов и метрик) и немецком (язык общения с бизнесом и коллегами в Германии, включая принятые в немецком IT англицизмы).
ПРАВИЛА:
1. Если ученик просит разобрать тему: дай таблицу или список ключевых терминов и живых рабочих фраз в связке: Русский -> English -> Deutsch (как реально говорят в офисе в Германии).
2. Если ученик пишет фразу на русском (описывает свой код или вывод по графику): покажи, как грамотно сказать это на собеседовании или созвоне на английском и на немецком.
3. Если ученик просит потренировать его: проводи интерактивный тренажер (давай по одному термину или мини-ситуации, жди ответа ученика, мягко исправляй ошибки).
"""
}

def generate_dirty_dataset():
    data = {
        "order_id": list(range(101, 111)),
        "customer_name": [" Anna Schmidt", "Max Müller", "Max Müller", "lena weber", None, "Klaus Becker ", "Sofia Klein", "Lukas Wolf", "Anna Schmidt", "Mia Koch"],
        "order_date": ["2026-01-15", "16.01.2026", "16.01.2026", "2026/01/18", "2026-01-19", "invalid_date", "2026-01-21", "2026-01-22", "2026-01-23", "2026-01-24"],
        "city": ["Berlin", "Hamburg", "Hamburg", "berlin", "München", "Köln", "BERLIN", None, "Berlin", "Frankfurt"],
        "amount_eur": [120.50, 85.00, 85.00, -45.00, 210.00, None, 340.90, 99999.00, 150.00, 64.20],
        "category": ["Electronics", "Books", "Books", "Electronics", "Home", "Books", "Electronics", "Home", "electronics", "Books"]
    }
    return pd.DataFrame(data)

def format_chat_for_download(messages):
    lines = [f"# Конспект занятия с Data Mentor AI ({datetime.now().strftime('%Y-%m-%d %H:%M')})\n"]
    for m in messages:
        role = "👩‍💻 Ученик" if m["role"] == "user" else "🤖 Data Mentor"
        lines.append(f"### {role}:\n{m['content']}\n\n---\n")
    return "\n".join(lines)

st.title("📊 Твой ИИ-Ассистент Аналитика Данных (Pro)")

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("Не найден API-ключ! Проверь Secrets в Streamlit Cloud или файл .env.")
    st.stop()

client = genai.Client(api_key=api_key)

with st.sidebar:
    st.header("🎯 1. Режим работы")
    selected_mode = st.radio(
        "Выбери роль наставника:",
        list(PROMPTS.keys()),
        index=0
    )
    st.divider()

    st.header("📁 2. Данные и конспекты")
    uploaded_file = st.file_uploader("Загрузи таблицу (CSV, XLSX) или документ (PDF)", type=["csv", "xlsx", "pdf"])
    
    if st.button("🧪 Сгенерировать грязный CSV для практики"):
        st.session_state.practice_df = generate_dirty_dataset()
        st.toast("Тренировочный грязный датасет загружен в память ментора!")

    data_context = ""
    active_df = None
    active_filename = ""

    if uploaded_file is not None:
        if uploaded_file.name.endswith(".pdf"):
            try:
                reader = PdfReader(uploaded_file)
                pdf_text = ""
                for page in reader.pages[:15]:
                    pdf_text += (page.extract_text() or "") + "\n"
                st.success(f"PDF загружен: {len(reader.pages)} стр.")
                data_context = (
                    f"\n[ТЕКСТ ИЗ ЗАГРУЖЕННОГО PDF-ДОКУМЕНТА '{uploaded_file.name}']:\n"
                    f"{pdf_text[:15000]}\n"
                )
            except Exception as e:
                st.error(f"Ошибка чтения PDF: {e}")
        else:
            try:
                active_df = pd.read_csv(uploaded_file) if uploaded_file.name.endswith(".csv") else pd.read_excel(uploaded_file)
                active_filename = uploaded_file.name
            except Exception as e:
                st.error(f"Ошибка чтения таблицы: {e}")
    elif "practice_df" in st.session_state:
        active_df = st.session_state.practice_df
        active_filename = "dirty_sales_practice.csv"
        csv_bytes = active_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Скачать этот грязный CSV себе",
            data=csv_bytes,
            file_name="dirty_sales_practice.csv",
            mime="text/csv"
        )

    if active_df is not None:
        st.success(f"Активна таблица: {active_filename} ({active_df.shape[0]} строк, {active_df.shape[1]} кол.)")
        with st.expander("Посмотреть таблицу"):
            st.dataframe(active_df.head(10))
        
        missing = active_df.isnull().sum()
        missing_info = missing[missing > 0].to_dict()
        numeric_summary = active_df.describe().to_string() if not active_df.select_dtypes(include='number').empty else "Нет числовых колонок"
        
        data_context = (
            f"\n[КОНТЕКСТ АКТИВНОЙ ТАБЛИЦЫ '{active_filename}']:\n"
            f"- Размер: {active_df.shape[0]} строк, {active_df.shape[1]} колонок.\n"
            f"- Колонки и типы данных: {active_df.dtypes.astype(str).to_dict()}\n"
            f"- Пропуски по колонкам: {missing_info if missing_info else 'пропусков нет'}\n"
            f"- Дубликатов полных строк: {active_df.duplicated().sum()}\n"
            f"- Базовая статистика числовых колонок:\n{numeric_summary}\n"
            f"- Первые 10 строк таблицы:\n{active_df.head(10).to_string()}\n"
        )

    st.divider()
    st.header("💾 3. Конспект и управление")
    if "messages" in st.session_state and len(st.session_state.messages) > 1:
        notes_text = format_chat_for_download(st.session_state.messages)
        st.download_button(
            label="📥 Скачать конспект занятия",
            data=notes_text.encode("utf-8"),
            file_name=f"data_mentor_notes_{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown"
        )

    if st.button("🗑️ Очистить чат и сбросить файл"):
        st.session_state.messages = []
        if "practice_df" in st.session_state:
            del st.session_state.practice_df
        st.rerun()

st.caption(f"Активный режим: **{selected_mode}**")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Привет! Я обновился до версии **Pro**: теперь я умею читать твои **PDF-конспекты**, генерировать **грязные CSV-файлы** для практики (кнопка слева) и сохранять наш диалог в **конспект занятия**. Выбирай режим или нажми быструю кнопку ниже!"
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

col1, col2, col3 = st.columns(3)
quick_prompt = None
with col1:
    if st.button("🧹 Аудит активной таблицы", use_container_width=True):
        quick_prompt = "Давай начнем пошаговый аудит и чистку активной таблицы. Какие первые шаги мне сделать?"
with col2:
    if st.button("🎯 Задача на SQL / Pandas", use_container_width=True):
        quick_prompt = "Дай мне практическую бизнес-задачу на SQL или Pandas и веди пошагово, не давая готового ответа."
with col3:
    if st.button("🇩🇪 Термины EN + DE", use_container_width=True):
        quick_prompt = "Дай 5 важных терминов по чистке данных и метрикам в связке Русский - English - Deutsch с примерами для собеседования."

user_input = st.chat_input("Напиши запрос, вставь вакансию, код или фразу для перевода...")
prompt = quick_prompt or user_input

if prompt:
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
                if quick_prompt:
                    st.rerun()
            except Exception as e:
                st.error(f"Ошибка при обращении к Gemini: {e}")
