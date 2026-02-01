from __future__ import annotations

import sys
import uuid
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.append(str(ROOT / "src"))

from insta_parser.data_sources import (  # noqa: E402
    DEFAULT_FINGERPRINTS,
    DEFAULT_PROXIES,
    DEFAULT_USER_AGENTS,
    fetch_public_fingerprints,
    fetch_public_proxies,
    fetch_public_user_agents,
)
from insta_parser.proxy_check import check_proxy  # noqa: E402


def _init_state() -> None:
    st.session_state.setdefault("accounts", [])
    st.session_state.setdefault("proxies", DEFAULT_PROXIES.copy())
    st.session_state.setdefault("user_agents", DEFAULT_USER_AGENTS.copy())
    st.session_state.setdefault("fingerprints", DEFAULT_FINGERPRINTS.copy())
    st.session_state.setdefault("active_proxy", None)
    st.session_state.setdefault("active_user_agent", None)
    st.session_state.setdefault("active_fingerprint", None)
    st.session_state.setdefault("use_public_sources", False)
    st.session_state.setdefault("use_custom_sources", True)
    st.session_state.setdefault("proxy_check_results", [])
    st.session_state.setdefault("targets", [])
    st.session_state.setdefault("logs", [])


st.set_page_config(page_title="Instagram Parser", layout="wide")
_init_state()

st.markdown(
    """
    <style>
    :root {
      --bg: #f2f2f2;
      --panel: #ffffff;
      --accent: #4d4d4d;
    }
    .stApp {
      background: var(--bg);
    }
    .panel {
      background: var(--panel);
      border-radius: 18px;
      padding: 20px;
      box-shadow: 0 4px 16px rgba(0,0,0,0.06);
      margin-bottom: 16px;
    }
    .pill {
      display: inline-block;
      padding: 6px 14px;
      border-radius: 999px;
      background: #e6e6e6;
      font-size: 12px;
      margin-right: 8px;
    }
    .big-button button {
      border-radius: 999px !important;
      padding: 0.6rem 1.6rem !important;
      background: #4d4d4d !important;
      color: white !important;
      border: none;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Instagram Parser")

home_tab, accounts_tab, sources_tab, results_tab = st.tabs(
    ["Старт", "Аккаунты", "Источники", "Результаты"]
)

with home_tab:
    st.markdown(
        """
        <div class="panel">
          <h3>Старт работы</h3>
          <p>Запускайте парсер, следите за прогрессом и состоянием подключений.</p>
          <div class="pill">Proxy Mode</div>
          <div class="pill">UA Mode</div>
          <div class="pill">Fingerprint Mode</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    start_col, config_col = st.columns([2, 3])
    with start_col:
        st.markdown("<div class='panel'>", unsafe_allow_html=True)
        st.subheader("Запуск")
        st.write("Здесь будет запуск и статус парсера.")
        st.button("Старт", key="start_parser", type="primary", use_container_width=True)
        st.button("Пауза", key="pause_parser", use_container_width=True)
        st.button("Остановить", key="stop_parser", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("<div class='panel'>", unsafe_allow_html=True)
        st.subheader("Цели")
        target_input = st.text_input("Добавить цель (username/URL)", key="target_input")
        if st.button("Добавить цель") and target_input:
            st.session_state.targets.append(target_input)
            st.session_state.logs.append(f"Добавлена цель: {target_input}")
        if st.session_state.targets:
            st.write("Активные цели:")
            for target in st.session_state.targets:
                st.write(f"- {target}")
        st.markdown("</div>", unsafe_allow_html=True)
    with config_col:
        st.markdown("<div class='panel'>", unsafe_allow_html=True)
        st.subheader("Активные настройки")
        st.write(f"Активный прокси: {st.session_state.active_proxy or 'не выбран'}")
        st.write(f"Активный user-agent: {st.session_state.active_user_agent or 'не выбран'}")
        st.write(
            "Активный fingerprint: "
            f"{st.session_state.active_fingerprint or 'не выбран'}"
        )
        st.markdown("</div>", unsafe_allow_html=True)
        st.markdown("<div class='panel'>", unsafe_allow_html=True)
        st.subheader("Логи")
        if st.session_state.logs:
            for entry in reversed(st.session_state.logs[-8:]):
                st.write(f"• {entry}")
        else:
            st.caption("Логи появятся после запуска парсера.")
        st.markdown("</div>", unsafe_allow_html=True)

with accounts_tab:
    st.markdown("<div class='panel'>", unsafe_allow_html=True)
    st.subheader("Аккаунты Instagram")
    with st.form("account_form"):
        username = st.text_input("Никнейм")
        email = st.text_input("Почта")
        password = st.text_input("Пароль", type="password")
        submitted = st.form_submit_button("Добавить аккаунт")
        if submitted and username:
            st.session_state.accounts.append(
                {
                    "id": str(uuid.uuid4()),
                    "username": username,
                    "email": email,
                    "password": password,
                }
            )
            st.success("Аккаунт добавлен.")
    if st.session_state.accounts:
        for account in st.session_state.accounts:
            cols = st.columns([3, 3, 2, 1])
            cols[0].write(account["username"])
            cols[1].write(account["email"] or "—")
            cols[2].write("••••••")
            if cols[3].button("Удалить", key=f"delete-{account['id']}"):
                st.session_state.accounts = [
                    item for item in st.session_state.accounts if item["id"] != account["id"]
                ]
                st.experimental_rerun()
    st.markdown("</div>", unsafe_allow_html=True)

with sources_tab:
    st.markdown("<div class='panel'>", unsafe_allow_html=True)
    st.subheader("Прокси, User-Agent, Fingerprint")
    st.checkbox("Использовать открытые источники", key="use_public_sources")
    st.checkbox("Использовать мои списки", key="use_custom_sources")

    if st.button("Загрузить из открытых источников"):
        if st.session_state.use_public_sources:
            st.session_state.user_agents = fetch_public_user_agents()
            st.session_state.proxies = fetch_public_proxies()
            st.session_state.fingerprints = fetch_public_fingerprints()
            st.success("Данные загружены из открытых источников.")
        else:
            st.warning("Включите переключатель для открытых источников.")

    proxy_col, ua_col, fp_col = st.columns(3)

    with proxy_col:
        st.markdown("#### Прокси")
        new_proxy = st.text_input("Добавить прокси", key="new_proxy")
        if st.button("Добавить прокси") and new_proxy:
            st.session_state.proxies.append(new_proxy)
        for proxy in st.session_state.proxies:
            selected = st.session_state.active_proxy == proxy
            if st.checkbox(proxy, value=selected, key=f"proxy-{proxy}"):
                st.session_state.active_proxy = proxy
        if st.button("Проверить активный прокси"):
            if st.session_state.active_proxy:
                result = check_proxy(st.session_state.active_proxy)
                st.session_state.proxy_check_results.append(result)
            else:
                st.warning("Сначала выберите активный прокси.")

    with ua_col:
        st.markdown("#### User-Agent")
        new_ua = st.text_area("Добавить user-agent", key="new_ua")
        if st.button("Добавить user-agent") and new_ua:
            st.session_state.user_agents.append(new_ua)
        for ua in st.session_state.user_agents:
            selected = st.session_state.active_user_agent == ua
            if st.checkbox(ua[:60], value=selected, key=f"ua-{ua}"):
                st.session_state.active_user_agent = ua

    with fp_col:
        st.markdown("#### Fingerprints")
        for fp in st.session_state.fingerprints:
            label = f"{fp['locale']} | {fp['timezone']} | {fp['platform']} | {fp['viewport']}"
            selected = st.session_state.active_fingerprint == label
            if st.checkbox(label, value=selected, key=f"fp-{label}"):
                st.session_state.active_fingerprint = label

    st.markdown("</div>", unsafe_allow_html=True)

with results_tab:
    st.markdown("<div class='panel'>", unsafe_allow_html=True)
    st.subheader("Результаты")
    st.write("В этой таблице будут результаты парсинга (включая все аккаунты).")
    st.dataframe(
        [
            {
                "username": "example_user",
                "email": "example@mail.com",
                "phone": "+1 000 000 0000",
                "status": "parsed",
            }
        ]
    )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='panel'>", unsafe_allow_html=True)
    st.subheader("Проверка прокси")
    if st.session_state.proxy_check_results:
        st.dataframe([
            {
                "proxy": result.proxy,
                "ok": result.ok,
                "ip": result.ip,
                "country": result.country,
                "region": result.region,
                "city": result.city,
                "error": result.error,
            }
            for result in st.session_state.proxy_check_results
        ])
    else:
        st.caption("Проверки пока не запускались.")
    st.markdown("</div>", unsafe_allow_html=True)
