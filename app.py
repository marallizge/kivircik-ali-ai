import traceback
import urllib.parse

import google.generativeai as genai
import streamlit as st


st.set_page_config(
    page_title="Kıvırcık Ali AI - Türkü Mirası",
    page_icon="🎵",
    layout="centered",
)

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #0f1117 0%, #171a22 100%);
            color: #f3f5f7;
        }
        .main-title {
            font-size: 2rem;
            font-weight: 700;
            color: #f8fafc;
            margin-bottom: 0.35rem;
        }
        .sub-text {
            color: #cbd5e1;
            line-height: 1.6;
            margin-bottom: 1.2rem;
        }
        .info-card {
            background: rgba(30, 41, 59, 0.45);
            border: 1px solid rgba(148, 163, 184, 0.25);
            border-radius: 12px;
            padding: 14px 16px;
            margin: 10px 0 18px 0;
            color: #dbeafe;
        }
        .analysis-box {
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid rgba(96, 165, 250, 0.35);
            border-radius: 12px;
            padding: 12px 14px;
            color: #dbeafe;
            margin-top: 12px;
        }
        .meta-box {
            background: rgba(22, 28, 45, 0.7);
            border: 1px solid rgba(125, 211, 252, 0.3);
            border-radius: 12px;
            padding: 12px 14px;
            margin-top: 12px;
            color: #e2e8f0;
        }
        .small-note {
            color: #94a3b8;
            font-size: 0.9rem;
            margin-top: 6px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="main-title">Kıvırcık Ali AI - Türkü Mirası</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-text">Bir konu ver, ozanlık geleneğinin ruhunu taşıyan 4 dörtlük bir türkü sözü üretelim.</div>',
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="info-card">
    Kıvırcık Ali, halk ozanlığı geleneğinin çağdaş yorumcularından biri olarak; sazı, sözü ve içten anlatımıyla
    Anadolu'nun toplumsal hafızasını, gurbeti, dostluğu ve hasreti türkülere taşımıştır.
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Ayarlar")
    api_key = st.text_input("Google API Anahtarınızı Girin", type="password")
    st.caption("Anahtar sadece bu oturum için kullanılır.")


def list_usable_models() -> list[str]:
    """Bu API anahtarı ile generateContent destekleyen modelleri listeler."""
    usable = []
    for model_info in genai.list_models():
        methods = getattr(model_info, "supported_generation_methods", []) or []
        if "generateContent" in methods:
            raw_name = getattr(model_info, "name", "")
            if raw_name:
                usable.append(raw_name.replace("models/", ""))
    return sorted(set(usable))


def safe_extract_text(response) -> str:
    """Farklı response formatlarından metni güvenli çıkarır."""
    text = getattr(response, "text", None)
    if text:
        return text.strip()

    pieces = []
    for candidate in getattr(response, "candidates", None) or []:
        content = getattr(candidate, "content", None)
        for part in getattr(content, "parts", None) or []:
            p_text = getattr(part, "text", None)
            if p_text:
                pieces.append(p_text)
    return "\n".join(pieces).strip()


def build_model_order(usable_models: list[str]) -> list[str]:
    """404 hatasını azaltmak için erişilebilir modellere göre güvenli sıra üretir."""
    preferred = [
        "gemini-1.5-flash",
        "gemini-1.5-flash-latest",
        "gemini-1.5-pro",
        "gemini-1.5-pro-latest",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
    ]
    ordered = [m for m in preferred if m in usable_models]
    ordered += [m for m in usable_models if m not in ordered]
    return ordered


def parse_output(full_text: str):
    marker_analiz = "DUYGU ANALIZI:"
    marker_ilham = "ILHAM SARKI:"
    marker_hikaye = "SARKI HIKAYESI:"

    turku = full_text.strip()
    analiz = "Analiz ayrıca üretilemedi."
    ilham_sarki = "Belirtilmedi"
    sarki_hikayesi = "Hikaye belirtilmedi."

    if marker_analiz in full_text:
        turku_part, rest = full_text.split(marker_analiz, 1)
        turku = turku_part.strip()
        rest = rest.strip()

        if marker_ilham in rest:
            analiz_part, rest2 = rest.split(marker_ilham, 1)
            analiz = analiz_part.strip()
            rest2 = rest2.strip()

            if marker_hikaye in rest2:
                ilham_part, hikaye_part = rest2.split(marker_hikaye, 1)
                ilham_sarki = ilham_part.strip()
                sarki_hikayesi = hikaye_part.strip()
            else:
                ilham_sarki = rest2.strip()
        else:
            analiz = rest

    return turku, analiz, ilham_sarki, sarki_hikayesi


def turku_uret(konu: str, key: str):
    """
    Gemini ile:
    - 4 dörtlük türkü
    - duygu analizi
    - ilham şarkı
    - kısa hikaye
    üretir.
    """
    genai.configure(api_key=key)
    usable_models = []
    fallback_candidates = [
        "gemini-1.5-flash",
        "gemini-1.5-flash-latest",
        "gemini-1.5-pro",
        "gemini-1.5-pro-latest",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
    ]
    try:
        usable_models = list_usable_models()
    except Exception:
        # list_models bazı ortamlarda yetki/versiyon nedeniyle hata verebilir.
        # Bu durumda bilinen aday modelleri sırayla deneyerek devam ediyoruz.
        usable_models = []

    ordered_models = build_model_order(usable_models) if usable_models else fallback_candidates

    prompt = f"""
Sen bir halk ozanısın. Kullanıcı konusu: "{konu}".

Kurallar:
1) Kıvırcık Ali ozanlık üslubunu andıran, duygulu ve samimi bir dil kullan.
2) Tam olarak 4 dörtlük yaz (her dörtlük 4 satır).
3) Türkçe yaz, sade ama etkileyici imgeler kullan.
4) Siyaset, nefret, aşağılama veya zararlı içerikten kaçın.
5) Dörtlüklerden sonra şu satırları sırayla ekle:
DUYGU ANALIZI: <2-3 cümle>
ILHAM SARKI: <Kıvırcık Ali'den bir eser adı>
SARKI HIKAYESI: <en fazla 3 cümle, kısa bağlam>
"""

    last_exc = None
    used_model = None
    full_text = None

    for model_name in ordered_models:
        try:
            model = genai.GenerativeModel(model_name=model_name)
            response = model.generate_content(prompt)
            text = safe_extract_text(response)
            if not text:
                raise ValueError(f"{model_name} boş yanıt döndürdü.")
            used_model = model_name
            full_text = text
            break
        except Exception as err:
            last_exc = err

    if not full_text:
        raise RuntimeError(
            "Modelden geçerli yanıt alınamadı. Son hata: "
            f"{type(last_exc).__name__}: {last_exc}"
        ) from last_exc

    turku, analiz, ilham_sarki, sarki_hikayesi = parse_output(full_text)
    youtube_query = f"Kıvırcık Ali {ilham_sarki}"
    youtube_link = (
        "https://www.youtube.com/results?search_query="
        + urllib.parse.quote_plus(youtube_query)
    )

    return turku, analiz, ilham_sarki, sarki_hikayesi, youtube_link, used_model, usable_models


konu = st.text_input(
    "Türkü konusu girin (ör. gurbet, dostluk, hasret)",
    placeholder="Örn: gurbet",
)

if st.button("Türkü Yak", type="primary", use_container_width=True):
    if not api_key.strip():
        st.warning("Lütfen sol tarafa API anahtarınızı girin")
    elif not konu.strip():
        st.warning("Lütfen bir türkü konusu girin.")
    else:
        with st.spinner("Türkü yakılıyor..."):
            try:
                (
                    turku,
                    analiz,
                    ilham_sarki,
                    sarki_hikayesi,
                    youtube_link,
                    used_model,
                    usable_models,
                ) = turku_uret(konu.strip(), api_key.strip())

                st.success("Türkün hazır!")
                st.caption(f"Kullanılan model: {used_model}")
                st.subheader("Üretilen Türkü")
                st.write(turku)

                st.markdown('<div class="analysis-box">', unsafe_allow_html=True)
                st.subheader("Duygu Analizi")
                st.write(analiz)
                st.markdown("</div>", unsafe_allow_html=True)

                st.markdown('<div class="meta-box">', unsafe_allow_html=True)
                st.subheader("İlham ve Kaynak Notu")
                st.write(f"**İlham Alınan Şarkı:** {ilham_sarki}")
                st.write(f"**Şarkı Hikayesi:** {sarki_hikayesi}")
                st.markdown(f"[YouTube'da Ara]({youtube_link})")
                st.markdown("</div>", unsafe_allow_html=True)

                if usable_models:
                    st.markdown(
                        '<div class="small-note">Erişilebilen modeller: '
                        + ", ".join(usable_models)
                        + "</div>",
                        unsafe_allow_html=True,
                    )

            except Exception as e:
                st.error("Türkü üretilemedi.")
                st.exception(e)

                err_last_error = getattr(e, "last_error", None)
                err_args = getattr(e, "args", None)
                err_type = type(e).__name__
                err_repr = repr(e)
                tb_text = traceback.format_exc()

                model_debug = "Model listesi alınamadı."
                try:
                    genai.configure(api_key=api_key.strip())
                    available = list_usable_models()
                    model_debug = ", ".join(available) if available else "Boş liste."
                except Exception as model_err:
                    model_debug = f"ListModels hatası: {type(model_err).__name__}: {model_err}"

                st.markdown("### Hata Detayları")
                st.code(
                    "\n".join(
                        [
                            f"Hata Turu: {err_type}",
                            f"repr(e): {err_repr}",
                            f"args: {err_args}",
                            f"last_error: {err_last_error}",
                            f"Erisilebilir modeller: {model_debug}",
                            "",
                            "Traceback:",
                            tb_text,
                        ]
                    )
                )
