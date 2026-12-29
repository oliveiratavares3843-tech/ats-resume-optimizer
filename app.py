from datetime import datetime, timezone
import json
import os
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import streamlit as st

st.set_page_config(page_title="Copiloto Gupy", page_icon="🎯", layout="wide")

if "dataset_registros" not in st.session_state:
  st.session_state["dataset_registros"] = []


class AnaliseGupy(BaseModel):
  score_aderencia: int = Field(
      description="Nota de 0 a 100 de aderência real entre currículo e vaga."
  )
  requisitos_eliminatorios: list[str] = Field(
      description=(
          "Lista de requisitos obrigatórios da vaga e status (Atende / Atenção"
          " / Não atende)."
      )
  )
  palavras_chave: list[str] = Field(
      description=(
          "Até 20 habilidades e palavras-chave exatas extraídas da vaga para"
          " marcar na Gupy."
      )
  )
  resumo_profissional: str = Field(
      description=(
          "Texto otimizado para o campo 'Apresente-se / Resumo' da Gupy (máx."
          " 600 caracteres), sem inventar fatos."
      )
  )
  experiencias_otimizadas: str = Field(
      description=(
          "Reescrita dos tópicos de experiência real do candidato incorporando"
          " as palavras-chave da vaga de forma natural."
      )
  )
  dicas_triagem: list[str] = Field(
      description=(
          "Alertas sobre perguntas eliminatórias ou pontos de destaque para"
          " entrevista."
      )
  )


with st.sidebar:
  st.header("Configuração")
  api_key_secret = st.secrets.get(
      "GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", "")
  )
  if api_key_secret:
    api_key = api_key_secret
    st.success("Motor de IA conectado")
  else:
    api_key = st.text_input("Gemini API Key", type="password")

  modelo = st.selectbox(
      "Modelo", ["gemini-3.5-flash-lite", "gemini-3.5-flash"], index=0
  )

  st.divider()
  st.header("Exportar Dataset")
  qtd = len(st.session_state["dataset_registros"])
  if qtd > 0:
    conteudo_jsonl = "\n".join(st.session_state["dataset_registros"]) + "\n"
    st.download_button(
        label=f"📥 Baixar Dataset ({qtd} registros)",
        data=conteudo_jsonl.encode("utf-8"),
        file_name="ats_matching_dataset.jsonl",
        mime="application/jsonl",
        use_container_width=True,
    )
  else:
    st.caption("Gere uma análise para habilitar o download.")

st.title("🎯 Copiloto de Otimização para Gupy")
st.markdown(
    "Cole a descrição da vaga e gere os campos estruturados com base"
    " **estritamente** no seu histórico real."
)

col1, col2 = st.columns(2)

with col1:
  st.subheader("1. Seu Currículo Base (Fatos Reais)")
  curriculo_base = st.text_area(
      "Cole aqui suas experiências, formação, projetos e ferramentas reais:",
      height=320,
      placeholder=(
          "Ex: Formação em Análise e Desenvolvimento de"
          " Sistemas...\nExperiência com Python, SQL, automação...\nProjetos"
          " desenvolvidos..."
      ),
  )

with col2:
  st.subheader("2. Descrição da Vaga (Gupy)")
  descricao_vaga = st.text_area(
      "Cole aqui o texto completo da vaga (Responsabilidades + Requisitos):",
      height=320,
      placeholder="Cole todo o texto da página da vaga na Gupy...",
  )

if st.button(
    "Analisar Aderência e Gerar Campos", type="primary", use_container_width=True
):
  if not api_key:
    st.error("Insira sua API Key do Gemini na barra lateral ou nos Secrets.")
  elif not curriculo_base.strip() or not descricao_vaga.strip():
    st.warning("Preencha tanto o currículo base quanto a descrição da vaga.")
  else:
    with st.spinner("Analisando requisitos e otimizando textos..."):
      try:
        client = genai.Client(api_key=api_key)

        prompt = f"""
        Você é um especialista em recrutamento e algoritmos de triagem semântica (ATS/Gupy).
        Analise o CURRÍCULO BASE do candidato em relação à DESCRIÇÃO DA VAGA.

        REGRAS ESTRITAS:
        1. NUNCA invente experiências, cargos, diplomas ou ferramentas que não estejam no currículo base.
        2. Adapte apenas o vocabulário e a ênfase para refletir os termos exatos da vaga onde houver correspondência real.
        3. Mantenha tom profissional, direto e humano (evite clichês genéricos de IA como 'apaixonado por desafios' ou 'profissional dinâmico').

        CURRÍCULO BASE:
        {curriculo_base}

        DESCRIÇÃO DA VAGA:
        {descricao_vaga}
        """

        response = client.models.generate_content(
            model=modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AnaliseGupy,
                temperature=0.2,
            ),
        )

        resultado = AnaliseGupy.model_validate_json(response.text)

        registro = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "language": "pt-BR",
            "domain": "ATS Recruitment & Resume Optimization",
            "input": {
                "resume": curriculo_base,
                "job_description": descricao_vaga,
            },
            "output": resultado.model_dump(),
        }
        st.session_state["dataset_registros"].append(
            json.dumps(registro, ensure_ascii=False)
        )

        st.divider()
        st.subheader(f"📊 Aderência Estimada: {resultado.score_aderencia}%")
        st.progress(resultado.score_aderencia / 100)

        conteudo_atual = "\n".join(st.session_state["dataset_registros"]) + "\n"
        st.download_button(
            label=(
                "📥 Baixar Dataset Atualizado"
                f" ({len(st.session_state['dataset_registros'])} registros)"
            ),
            data=conteudo_atual.encode("utf-8"),
            file_name="ats_matching_dataset.jsonl",
            mime="application/jsonl",
        )

        tab1, tab2, tab3, tab4 = st.tabs([
            "📝 Resumo e Experiências (Copiar)",
            "🏷️ Habilidades (Tags)",
            "⚠️ Requisitos Eliminatórios",
            "💡 Dicas para Etapas",
        ])

        with tab1:
          st.markdown("**Campo: Apresente-se / Resumo Profissional**")
          st.code(resultado.resumo_profissional, language="text")
          st.markdown("**Campo: Experiências Otimizadas**")
          st.code(resultado.experiencias_otimizadas, language="text")

        with tab2:
          st.markdown("**Palavras-chave para marcar na Gupy:**")
          st.write(", ".join(resultado.palavras_chave))

        with tab3:
          for req in resultado.requisitos_eliminatorios:
            st.write(f"- {req}")

        with tab4:
          for dica in resultado.dicas_triagem:
            st.write(f"- {dica}")

      except Exception as e:
        st.error(f"Erro ao processar: {e}")

