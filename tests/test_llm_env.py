"""El .env de Windows (BOM, CRLF, export, comillas) debe leerse bien."""
from src.chatbot import llm


def test_env_con_bom_y_crlf(tmp_path, monkeypatch):
    (tmp_path / ".env").write_bytes(
        b'\xef\xbb\xbfLLM_API_KEY="clave"\r\nexport LLM_BASE_URL=http://x\r\n# comentario\r\nLLM_MODEL=m\r\n')
    for k in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(llm, "RAIZ", tmp_path)
    llm._cargar_env()
    assert llm.disponible()
    assert llm._cfg() == ("clave", "http://x", "m")
