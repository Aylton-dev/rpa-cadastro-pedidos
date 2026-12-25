from datetime import datetime
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from browser import createDriver
from config import (
    APP_PASSWORD,
    APP_USER,
    BASE_URL,
    INPUT_FILE,
    MAX_RETRIES,
    REPORT_FILE,
    SCREENSHOTS_DIR,
    setup_logger,
)
from pages import LoginPage, OrderPage
from selenium.common.exceptions import NoAlertPresentException, WebDriverException

logger = setup_logger()

def _clean_text(value) -> str:
    if value is None or pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text

def ensure_sample_input(path: Path):
    if path.exists(): 
        return
    sample = pd.DataFrame(
        [
            {
                "id_pedido": 101,
                "nome": "Ana",
                "sobrenome": "Silva",
                "cep": "54759-000",
                "produto": "Sauce Labs Backpack",
                "status": "",
                "tentativas": 0,
                "mensagem": "",
                "processado_em": "",
            },
            {
                "id_pedido": 102,
                "nome": "Carlos",
                "sobrenome": "Souza",
                "cep": "",  # Erro proposital: CEP vazio
                "produto": "Sauce Labs Bike Light",
                "status": "",
                "tentativas": 0,
                "mensagem": "",
                "processado_em": "",
            },
            {
                "id_pedido": 103,
                "nome": "Mariana",
                "sobrenome": "Lima",
                "cep": "50010-000",
                "produto": "Sauce Labs Bolt T-Shirt",
                "status": "",
                "tentativas": 0,
                "mensagem": "",
                "processado_em": "",
            },
        ]
    )

    sample.to_excel(path, index=False)
    logger.info(f"Planilha de exemplo criada em: {path}")

def style_excel_report(path: Path):
    wb = load_workbook(path)
    ws = wb.active

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    ok_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    err_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")

    headers = {}
    for col_idx, cell in enumerate(ws[1], start=1):
        cell.fill = header_fill
        cell.font = header_font
        headers[cell.value] = col_idx

    status_col = headers.get("status")
    for row in range(2, ws.max_row + 1):
        if status_col:
            status_cell = ws.cell(row=row, column=status_col)
            if status_cell.value == "SUCESSO":
                status_cell.fill = ok_fill
            elif status_cell.value == "ERRO":
                status_cell.fill = err_fill

    for column_cells in ws.columns:
        max_len = max(len(str(c.value or "")) for c in column_cells)
        ws.column_dimensions[column_cells[0].column_letter].width = max_len + 4

    ws.auto_filter.ref = ws.dimensions
    wb.save(path)

def dismiss_alert_if_present(driver) -> bool:
    if driver is None:
        return False
    try:
        alert = driver.switch_to.alert
        msg = alert.text
        alert.dismiss()
        logger.warning(f"Alerta fechado automaticamente: {msg}")
        return True
    except NoAlertPresentException:
        return False
    except WebDriverException:
        return False

def save_screenshot(driver, order_id) -> str:
    if driver is None:
        return "driver_indisponivel"
    dismiss_alert_if_present(driver)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = SCREENSHOTS_DIR / f"erro_pedido_{order_id}_{ts}.png"
    try:
        driver.save_screenshot(str(path))
        return path.name
    except WebDriverException as exc:
        logger.warning(f"Falha ao salvar screenshot do pedido {order_id}: {exc}")
        return "falha_print"

def validate_order_data(nome: str, sobrenome: str, cep: str, produto: str):
    faltantes = []
    if not nome:
        faltantes.append("nome")
    if not sobrenome:
        faltantes.append("sobrenome")
    if not cep:
        faltantes.append("cep")
    if not produto:
        faltantes.append("produto")
    if faltantes:
        raise ValueError(f"Campos obrigatórios ausentes: {', '.join(faltantes)}")

def process_order(order_page: OrderPage, nome: str, sobrenome: str, cep: str, produto: str) -> str:
    order_page.reset_to_inventory(BASE_URL)
    order_page.add_product_by_name(produto)
    return order_page.submit_checkout(
        first_name=nome,
        last_name=sobrenome,
        postal_code=cep,
    )

def main():
    ensure_sample_input(INPUT_FILE)
    df = None
    driver = None

    try:
        df = pd.read_excel(INPUT_FILE)
        for col in ("status", "mensagem", "processado_em"):
            if col not in df.columns:
                df[col] = ""
            df[col] = df[col].astype("object")
        if "tentativas" not in df.columns:
            df["tentativas"] = 0

        logger.info(f"Iniciando lote com {len(df)} registro(s).")
        driver = createDriver()

        login_page = LoginPage(driver)
        login_page.open(BASE_URL)
        login_page.login(APP_USER, APP_PASSWORD)
        logger.info("Login realizado com sucesso.")

        order_page = OrderPage(driver)

        for idx, row in df.iterrows():
            order_id = row["id_pedido"]
            nome = _clean_text(row.get("nome"))
            sobrenome = _clean_text(row.get("sobrenome"))
            cep = _clean_text(row.get("cep"))
            produto = _clean_text(row.get("produto"))

            if _clean_text(row.get("status")).upper() == "SUCESSO":
                logger.info(f"Pedido {order_id} já processado (SUCESSO). Pulando.")
                continue

            success = False
            last_error = ""

            for attempt in range(1, MAX_RETRIES + 1):
                try:
                    dismiss_alert_if_present(driver)
                    logger.info(f"Pedido {order_id} - Tentativa {attempt}/{MAX_RETRIES}")
                    validate_order_data(nome, sobrenome, cep, produto)
                    msg = process_order(order_page, nome, sobrenome, cep, produto)
                    df.at[idx, "status"] = "SUCESSO"
                    df.at[idx, "tentativas"] = attempt
                    df.at[idx, "mensagem"] = msg
                    df.at[idx, "processado_em"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    logger.info(f"Pedido {order_id} finalizado: {msg}")
                    success = True
                    break
                except Exception as exc:
                    dismiss_alert_if_present(driver)
                    last_error = str(exc).splitlines()[0] if str(exc) else exc.__class__.__name__
                    logger.warning(f"Pedido {order_id} falhou na tentativa {attempt}: {last_error}")

            if not success:
                screenshot_name = save_screenshot(driver, order_id)
                df.at[idx, "status"] = "ERRO"
                df.at[idx, "tentativas"] = MAX_RETRIES
                df.at[idx, "mensagem"] = f"{last_error} | Print: {screenshot_name}"
                df.at[idx, "processado_em"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                logger.error(f"Pedido {order_id} marcado como ERRO. Print: {screenshot_name}")

    finally:
        if driver is not None:
            try:
                driver.quit()
            except WebDriverException:
                pass

        if df is not None:
            df.to_excel(REPORT_FILE, index=False)
            style_excel_report(REPORT_FILE)
            logger.info(f"Relatório final salvo e formatado em: {REPORT_FILE}")

if __name__ == "__main__":
    main()