import sys
import os
import asyncio
import urllib.parse
from datetime import datetime


class NullWriter:
    def write(self, *args, **kwargs): pass
    def flush(self, *args, **kwargs): pass
    def isatty(self): return False


if sys.stdout is None: sys.stdout = NullWriter()
if sys.stderr is None: sys.stderr = NullWriter()

import flet as ft
from core import YoutubeDownloaderCore


def resource_path(relative_path: str) -> str:
    """Resolve o caminho absoluto de assets tanto em dev quanto no executável PyInstaller (_MEIPASS)."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


# --- TOKENS DE DESIGN: CYBERPUNK / DARK CRIMSON REFINED ---
BG_VOID             = "#070709"
BG_SURFACE          = "#111114"
BG_INPUT            = "#0A0A0D"
BG_PILL             = "#16161B"
BG_VAULT_IDLE       = "#121216"
BG_VAULT_ACTIVE     = "#0A1F18"
BORDER_SUBTLE       = "#1E1E24"
BORDER_CONTROL      = "#26262E"
BORDER_CONSOLE      = "#18181E"
CRIMSON_PRIMARY     = "#DC2626"
CRIMSON_DARK        = "#991B1B"
CRIMSON_DIM         = "#2A0808"
TEXT_PRIMARY        = "#F4F4F5"
TEXT_SECONDARY      = "#A1A1AA"
TEXT_MUTED          = "#52525B"
STATUS_OK           = "#10B981"
STATUS_WARN         = "#F59E0B"
STATUS_ERR          = "#EF4444"
RADIUS_CARD         = 12
RADIUS_CONTROL      = 8
MAX_WORKSPACE_WIDTH = 920
MAX_LOG_LINES       = 150


async def main(page: ft.Page):
    loop = asyncio.get_event_loop()

    def run_on_ui(fn):
        """Thread-safe: agenda execução de mutações de UI no event loop principal do Flet."""
        loop.call_soon_threadsafe(fn)

    # --- WINDOW & THEME CONFIGURATION ---
    page.title = "kojiDld // Secure Media Extractor"
    page.window.width = 860
    page.window.height = 760
    page.window.min_width = 740
    page.window.min_height = 660
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = BG_VOID
    page.padding = ft.Padding.symmetric(horizontal=28, vertical=20)
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.scroll = None

    ico_path = resource_path(os.path.join("assets", "logo.ico"))
    if os.path.isfile(ico_path):
        page.window.icon = ico_path

    page.theme = ft.Theme(
        use_material3=True,
        color_scheme_seed=CRIMSON_PRIMARY,
        color_scheme=ft.ColorScheme(
            primary=CRIMSON_PRIMARY,
            on_primary=TEXT_PRIMARY,
            primary_container=CRIMSON_DIM,
            on_primary_container=TEXT_PRIMARY,
            surface=BG_SURFACE,
            on_surface=TEXT_PRIMARY,
            outline=BORDER_SUBTLE,
            error=STATUS_ERR,
        ),
    )

    # --- 1. HERO HEADER CENTRALIZADO & MINIMALISTA (SEM CAIXA) ---
    # assets/logo.png tem canvas 400x400 com arte útil centralizada de 233x64 (padding transparente superior/inferior).
    # BoxFit.COVER em 420x104 preserva proporção 1:1 exata (sem distorção) exibindo a marca em ~245x67px sem cortes.
    logo_png_path = resource_path(os.path.join("assets", "logo.png"))
    if os.path.isfile(logo_png_path):
        hero_brand = ft.Container(
            content=ft.Image(
                src=logo_png_path,
                width=420,
                height=104,
                fit=ft.BoxFit.COVER,
            ),
            width=420,
            height=104,
            border_radius=52,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            alignment=ft.Alignment(0, 0),
            shadow=ft.BoxShadow(
                blur_radius=36,
                spread_radius=-8,
                color="#33DC2626",
            ),
        )
    else:
        hero_brand = ft.Row(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.TERMINAL_ROUNDED, color=CRIMSON_PRIMARY, size=28),
                    width=48,
                    height=48,
                    border_radius=12,
                    bgcolor=CRIMSON_DIM,
                    border=ft.Border.all(1, CRIMSON_DARK),
                    alignment=ft.Alignment(0, 0),
                    shadow=ft.BoxShadow(
                        blur_radius=24,
                        spread_radius=1,
                        color="#33DC2626",
                    ),
                ),
                ft.Text(
                    "KOJI DDL",
                    size=30,
                    weight=ft.FontWeight.W_900,
                    color=TEXT_PRIMARY,
                    style=ft.TextStyle(letter_spacing=2.5),
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=14,
            tight=True,
        )

    hero_accent_line = ft.Container(
        width=84,
        height=2,
        border_radius=2,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.CENTER_LEFT,
            end=ft.Alignment.CENTER_RIGHT,
            colors=["#33DC2626", CRIMSON_PRIMARY, "#33DC2626"],
        ),
    )

    hero_header = ft.Container(
        content=ft.Row(
            [
                ft.Column(
                    [
                        hero_brand,
                        hero_accent_line,
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    tight=True,
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        alignment=ft.Alignment(0, 0),
        padding=ft.Padding.only(top=2, bottom=4),
    )

    # --- 2. CARD PRINCIPAL UNIFICADO (PARÂMETROS + URLS + AÇÕES) ---
    url_inputs: list[ft.TextField] = []
    url_container = ft.Column(spacing=8)
    url_scroll_wrapper = ft.Container(content=url_container)
    current_batch_count = 1

    def generate_inputs(count: int, should_update: bool = True):
        nonlocal current_batch_count
        current_batch_count = count
        previous_values = [tf.value or "" for tf in url_inputs]
        url_inputs.clear()
        url_container.controls.clear()

        for i in range(count):
            preserved_val = previous_values[i] if i < len(previous_values) else ""
            tf = ft.TextField(
                value=preserved_val,
                label=f"TARGET STREAM #{i + 1:02d}" if count > 1 else "TARGET STREAM URL (YOUTUBE / TIKTOK)",
                hint_text="https://...",
                prefix_icon=ft.Icons.LINK_ROUNDED,
                border_radius=RADIUS_CONTROL,
                bgcolor=BG_INPUT,
                color=TEXT_PRIMARY,
                label_style=ft.TextStyle(color=TEXT_SECONDARY, size=11, weight=ft.FontWeight.W_600),
                hint_style=ft.TextStyle(color=TEXT_MUTED, size=12),
                border_color=BORDER_SUBTLE,
                focused_border_color=CRIMSON_PRIMARY,
                cursor_color=CRIMSON_PRIMARY,
                text_size=13,
                content_padding=ft.Padding.symmetric(horizontal=14, vertical=12),
                expand=True,
            )
            url_inputs.append(tf)
            # Envolvido em Row com expand=True para garantir 100% da largura do card sem bug de eixo na Column
            url_container.controls.append(ft.Row(controls=[tf]))

        if count >= 5:
            url_scroll_wrapper.height = 185
            url_container.scroll = ft.ScrollMode.AUTO
        else:
            url_scroll_wrapper.height = None
            url_container.scroll = None

        if should_update:
            sync_viewport_layout(do_update=False)
            page.update()

    def on_batch_change(e):
        val = str(batch_dropdown.value)
        count = int(val.split(" ")[0])
        generate_inputs(count, should_update=True)

    def on_format_change(e):
        is_audio = format_dropdown.value == "Audio (MP3)"
        quality_dropdown.disabled = is_audio
        page.update()

    batch_dropdown = ft.Dropdown(
        label="BATCH QUEUE",
        options=[
            ft.dropdown.Option("1 Link"),
            ft.dropdown.Option("3 Links"),
            ft.dropdown.Option("5 Links"),
            ft.dropdown.Option("10 Links"),
        ],
        value="1 Link",
        expand=1,
        border_radius=RADIUS_CONTROL,
        bgcolor=BG_INPUT,
        border_color=BORDER_SUBTLE,
        focused_border_color=CRIMSON_PRIMARY,
        label_style=ft.TextStyle(color=TEXT_SECONDARY, size=11, weight=ft.FontWeight.W_600),
        text_size=13,
        on_select=on_batch_change,  # type: ignore
    )

    format_dropdown = ft.Dropdown(
        label="OUTPUT CODEC",
        options=[
            ft.dropdown.Option("Video (MP4)"),
            ft.dropdown.Option("Audio (MP3)"),
        ],
        value="Video (MP4)",
        expand=1,
        border_radius=RADIUS_CONTROL,
        bgcolor=BG_INPUT,
        border_color=BORDER_SUBTLE,
        focused_border_color=CRIMSON_PRIMARY,
        label_style=ft.TextStyle(color=TEXT_SECONDARY, size=11, weight=ft.FontWeight.W_600),
        text_size=13,
        on_select=on_format_change,  # type: ignore
    )

    quality_dropdown = ft.Dropdown(
        label="STREAM PROFILE",
        options=[
            ft.dropdown.Option("High (Default)"),
            ft.dropdown.Option("Medium (720p)"),
            ft.dropdown.Option("Low (Eco)"),
        ],
        value="High (Default)",
        expand=1,
        border_radius=RADIUS_CONTROL,
        bgcolor=BG_INPUT,
        border_color=BORDER_SUBTLE,
        focused_border_color=CRIMSON_PRIMARY,
        label_style=ft.TextStyle(color=TEXT_SECONDARY, size=11, weight=ft.FontWeight.W_600),
        text_size=13,
    )

    settings_row = ft.Row(
        [batch_dropdown, format_dropdown, quality_dropdown],
        spacing=12,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )

    # Botões integrados à base do card principal
    EXTRACT_GRADIENT_ACTIVE = ft.LinearGradient(
        begin=ft.Alignment.CENTER_LEFT,
        end=ft.Alignment.CENTER_RIGHT,
        colors=[CRIMSON_PRIMARY, CRIMSON_DARK],
    )
    EXTRACT_SHADOW_ACTIVE = ft.BoxShadow(
        blur_radius=18,
        spread_radius=0,
        color="#26DC2626",
        offset=ft.Offset(0, 4),
    )

    btn_scan = ft.OutlinedButton(
        "SECURITY SCAN",
        icon=ft.Icons.SHIELD_OUTLINED,
        height=46,
        expand=1,
        style=ft.ButtonStyle(
            color=TEXT_PRIMARY,
            icon_color=TEXT_SECONDARY,
            bgcolor=BG_INPUT,
            side=ft.BorderSide(1, BORDER_CONTROL),
            shape=ft.RoundedRectangleBorder(radius=RADIUS_CONTROL),
        ),
    )

    btn_extract = ft.Button(
        "START EXTRACTION",
        icon=ft.Icons.BOLT_ROUNDED,
        height=46,
        expand=True,
        style=ft.ButtonStyle(
            bgcolor=ft.Colors.TRANSPARENT,
            overlay_color="#22FFFFFF",
            shadow_color=ft.Colors.TRANSPARENT,
            elevation=0,
            color=TEXT_PRIMARY,
            icon_color=TEXT_PRIMARY,
            shape=ft.RoundedRectangleBorder(radius=RADIUS_CONTROL),
        ),
    )

    btn_extract_shell = ft.Container(
        content=ft.Row(controls=[btn_extract]),
        expand=2,
        height=46,
        border_radius=RADIUS_CONTROL,
        gradient=EXTRACT_GRADIENT_ACTIVE,
        shadow=EXTRACT_SHADOW_ACTIVE,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
    )

    action_row = ft.Row(
        [btn_scan, btn_extract_shell],
        spacing=12,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )

    extractor_card = ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.TUNE_ROUNDED, color=CRIMSON_PRIMARY, size=15),
                        ft.Text(
                            "PIPELINE PARAMETERS",
                            size=11,
                            weight=ft.FontWeight.W_800,
                            color=TEXT_SECONDARY,
                            style=ft.TextStyle(letter_spacing=0.8),
                        ),
                    ],
                    spacing=6,
                ),
                settings_row,
                ft.Divider(height=6, thickness=1, color=BORDER_SUBTLE),
                url_scroll_wrapper,
                ft.Container(height=4),
                action_row,
            ],
            spacing=12,
            tight=True,
        ),
        bgcolor=BG_SURFACE,
        padding=20,
        border_radius=RADIUS_CARD,
        border=ft.Border.all(1, BORDER_SUBTLE),
        shadow=ft.BoxShadow(
            blur_radius=28,
            color="#40000000",
            offset=ft.Offset(0, 8),
        ),
    )

    generate_inputs(1, should_update=False)

    # --- 3. CARD COMPACTO DE TELEMETRIA & CONSOLE (ALTURA CONTROLADA) ---
    _BAR_HEIGHT = 6

    progress_bar = ft.ProgressBar(
        color=CRIMSON_PRIMARY,
        bgcolor=CRIMSON_DIM,
        value=0.0,
        bar_height=_BAR_HEIGHT,
    )
    progress_bar_infinite = ft.ProgressBar(
        color=CRIMSON_PRIMARY,
        bgcolor=CRIMSON_DIM,
        value=None,
        bar_height=_BAR_HEIGHT,
    )

    def _bar_wrapper(bar: ft.ProgressBar) -> ft.Container:
        return ft.Container(
            content=bar,
            border_radius=2,
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )

    progress_wrapper          = _bar_wrapper(progress_bar)
    progress_infinite_wrapper = _bar_wrapper(progress_bar_infinite)
    progress_wrapper.visible          = True
    progress_infinite_wrapper.visible = False

    bars_stack = ft.Column([progress_wrapper, progress_infinite_wrapper], spacing=0)

    status_text = ft.Text(
        "SYSTEM STANDBY // READY FOR EXTRACTION",
        color=TEXT_SECONDARY,
        size=12,
        weight=ft.FontWeight.W_700,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
        expand=True,
    )
    percent_text = ft.Text("0%", color=TEXT_MUTED, size=22, weight=ft.FontWeight.W_900)
    details_text = ft.Text(
        "SIZE: -- MB   //   SPEED: --   //   ETA: --",
        color=TEXT_MUTED,
        size=11,
        weight=ft.FontWeight.W_600,
    )

    log_list = ft.ListView(
        expand=True,
        spacing=4,
        auto_scroll=True,
    )

    LOG_LEVEL_COLORS = {
        "SYS":  TEXT_SECONDARY,
        "INFO": TEXT_SECONDARY,
        "OK":   STATUS_OK,
        "WARN": STATUS_WARN,
        "ERR":  STATUS_ERR,
    }

    def _make_log_line(msg: str, level: str = "INFO") -> ft.Text:
        tag = level.upper() if level else "INFO"
        ts = datetime.now().strftime("%H:%M:%S")
        color = LOG_LEVEL_COLORS.get(tag, TEXT_SECONDARY)
        return ft.Text(
            f"[{ts}] [{tag}] {msg}",
            font_family="Consolas",
            size=11,
            color=color,
            selectable=True,
        )

    def _append_log_sync(msg: str, level: str = "INFO", do_update: bool = True):
        log_list.controls.append(_make_log_line(msg, level))
        if len(log_list.controls) > MAX_LOG_LINES:
            del log_list.controls[:-MAX_LOG_LINES]
        if do_update:
            page.update()

    def append_log(msg: str, level: str = "INFO"):
        run_on_ui(lambda: _append_log_sync(msg, level, do_update=True))

    def clear_logs(e):
        log_list.controls.clear()
        _append_log_sync("CONSOLE BUFFER CLEARED", "SYS", do_update=True)

    # Linhas iniciais de boot no console
    _append_log_sync("KOJI DDL INITIALIZED // ENGINE STANDBY", "SYS", do_update=False)
    _append_log_sync("VAULT PATH READY — PASTE TARGET URL TO BEGIN", "SYS", do_update=False)

    btn_clear_pill = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.DELETE_SWEEP_ROUNDED, size=13, color=TEXT_SECONDARY),
                ft.Text(
                    "CLEAR",
                    size=10,
                    weight=ft.FontWeight.W_700,
                    color=TEXT_SECONDARY,
                    style=ft.TextStyle(letter_spacing=0.6),
                ),
            ],
            spacing=5,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=BG_PILL,
        border=ft.Border.all(1, BORDER_CONTROL),
        border_radius=6,
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        ink=True,
        on_click=clear_logs,
    )

    console_box = ft.Container(
        content=log_list,
        height=150,
        bgcolor=BG_INPUT,
        border=ft.Border.all(1, BORDER_CONSOLE),
        border_radius=RADIUS_CONTROL,
        padding=10,
    )

    telemetry_deck = ft.Container(
        content=ft.Column(
            [
                # Seção Superior: Status + Progresso
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Row(
                                    [
                                        ft.Icon(
                                            ft.Icons.MONITOR_HEART_OUTLINED,
                                            color=CRIMSON_PRIMARY,
                                            size=16,
                                        ),
                                        status_text,
                                    ],
                                    spacing=8,
                                    expand=True,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                percent_text,
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        bars_stack,
                        details_text,
                    ],
                    spacing=7,
                    tight=True,
                ),
                ft.Divider(height=1, thickness=1, color=BORDER_SUBTLE),
                # Seção Inferior: Live Pipeline Console (altura controlada)
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Row(
                                    [
                                        ft.Icon(ft.Icons.TERMINAL_ROUNDED, color=CRIMSON_PRIMARY, size=14),
                                        ft.Text(
                                            "PIPELINE ACTIVITY LOG",
                                            size=11,
                                            weight=ft.FontWeight.W_800,
                                            color=TEXT_SECONDARY,
                                            style=ft.TextStyle(letter_spacing=0.8),
                                        ),
                                    ],
                                    spacing=6,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                btn_clear_pill,
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        console_box,
                    ],
                    spacing=8,
                    tight=True,
                ),
            ],
            spacing=10,
            tight=True,
        ),
        bgcolor=BG_SURFACE,
        padding=16,
        border_radius=RADIUS_CARD,
        border=ft.Border.all(1, BORDER_SUBTLE),
        shadow=ft.BoxShadow(
            blur_radius=24,
            color="#33000000",
            offset=ft.Offset(0, 6),
        ),
        visible=True,
    )

    # --- 4. RODAPÉ UTILITÁRIO COM OPEN VAULT DINÂMICO (DIRETO NO FUNDO) ---
    footer_dot = ft.Container(
        width=7,
        height=7,
        border_radius=4,
        bgcolor=STATUS_OK,
    )
    footer_status = ft.Text(
        "ENGINE STANDBY",
        size=10,
        weight=ft.FontWeight.W_700,
        color=TEXT_MUTED,
        style=ft.TextStyle(letter_spacing=1.2),
    )

    vault_icon = ft.Icon(ft.Icons.FOLDER_OPEN_ROUNDED, size=15, color=TEXT_SECONDARY)
    vault_label = ft.Text(
        "OPEN VAULT",
        size=11,
        weight=ft.FontWeight.W_700,
        color=TEXT_SECONDARY,
        style=ft.TextStyle(letter_spacing=0.8),
    )
    vault_arrow = ft.Icon(ft.Icons.ARROW_OUTWARD_ROUNDED, size=14, color=TEXT_MUTED)

    btn_vault = ft.Container(
        content=ft.Row(
            [vault_icon, vault_label, vault_arrow],
            spacing=8,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        height=38,
        padding=ft.Padding.symmetric(horizontal=14, vertical=0),
        alignment=ft.Alignment(0, 0),
        bgcolor=BG_VAULT_IDLE,
        border=ft.Border.all(1, BORDER_CONTROL),
        border_radius=RADIUS_CONTROL,
        ink=True,
    )

    def set_footer_state(label: str, dot_color: str):
        footer_status.value = label
        footer_dot.bgcolor = dot_color

    def set_vault_highlight(active: bool):
        if active:
            btn_vault.bgcolor = BG_VAULT_ACTIVE
            btn_vault.border = ft.Border.all(1, STATUS_OK)
            btn_vault.shadow = ft.BoxShadow(
                blur_radius=18,
                spread_radius=0,
                color="#3310B981",
            )
            vault_icon.color = STATUS_OK
            vault_label.color = STATUS_OK
            vault_arrow.color = STATUS_OK
        else:
            btn_vault.bgcolor = BG_VAULT_IDLE
            btn_vault.border = ft.Border.all(1, BORDER_CONTROL)
            btn_vault.shadow = None
            vault_icon.color = TEXT_SECONDARY
            vault_label.color = TEXT_SECONDARY
            vault_arrow.color = TEXT_MUTED

    footer_bar = ft.Row(
        [
            ft.Row(
                [footer_dot, footer_status],
                spacing=8,
                tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            btn_vault,
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # --- HELPERS DE UI, NOTIFICAÇÕES (PAGE.SHOW_DIALOG) E LOCK/UNLOCK ---

    def _show_bar(numeric: bool):
        """Alterna entre barra de progresso numérica (True) e indeterminada (False)."""
        progress_wrapper.visible          = numeric
        progress_infinite_wrapper.visible = not numeric

    def _show_notification_sync(msg: str, level: str = "ERR"):
        """Exibe SnackBar via page.show_dialog sem limpar page.overlay nem afetar AlertDialogs."""
        for dlg in list(page._dialogs.controls):
            if isinstance(dlg, ft.SnackBar) and dlg.open:
                dlg.open = False

        if level == "OK":
            bg = STATUS_OK
            icon = ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED
        elif level == "WARN":
            bg = STATUS_WARN
            icon = ft.Icons.WARNING_AMBER_ROUNDED
        else:
            bg = STATUS_ERR
            icon = ft.Icons.ERROR_OUTLINE_ROUNDED

        snack = ft.SnackBar(
            content=ft.Row(
                [
                    ft.Icon(icon, color=TEXT_PRIMARY, size=18),
                    ft.Text(
                        msg,
                        color=TEXT_PRIMARY,
                        size=12,
                        weight=ft.FontWeight.W_700,
                        expand=True,
                    ),
                ],
                spacing=10,
            ),
            bgcolor=bg,
            behavior=ft.SnackBarBehavior.FLOATING,
            shape=ft.RoundedRectangleBorder(radius=RADIUS_CONTROL),
            margin=ft.Margin.all(16),
        )
        page.show_dialog(snack)

    def lock_ui():
        """Bloqueia controles de entrada e altera o botão principal para estado de processamento."""
        btn_extract.disabled          = True
        btn_extract.content           = "PROCESSING..."
        btn_extract.icon              = ft.Icons.HOURGLASS_TOP_ROUNDED
        btn_extract_shell.gradient    = None
        btn_extract_shell.bgcolor     = "#241416"
        btn_extract_shell.shadow      = None
        btn_scan.disabled             = True
        batch_dropdown.disabled       = True
        format_dropdown.disabled      = True
        quality_dropdown.disabled     = True
        for tf in url_inputs:
            tf.disabled = True

        set_vault_highlight(False)
        set_footer_state("PIPELINE ACTIVE", CRIMSON_PRIMARY)

        _show_bar(numeric=False)
        progress_bar.value = 0.0
        progress_bar.color = CRIMSON_PRIMARY
        status_text.color  = TEXT_SECONDARY
        percent_text.value = "..."
        percent_text.color = TEXT_PRIMARY
        details_text.value = "NEGOTIATING TLS HANDSHAKE & RESOLVING STREAM METADATA..."
        page.update()

    def unlock_ui():
        """Restaura o estado interativo dos controles respeitando a regra de áudio MP3."""
        btn_extract.disabled          = False
        btn_extract.content           = "START EXTRACTION"
        btn_extract.icon              = ft.Icons.BOLT_ROUNDED
        btn_extract_shell.bgcolor     = None
        btn_extract_shell.gradient    = EXTRACT_GRADIENT_ACTIVE
        btn_extract_shell.shadow      = EXTRACT_SHADOW_ACTIVE
        btn_scan.disabled             = False
        batch_dropdown.disabled       = False
        format_dropdown.disabled      = False
        quality_dropdown.disabled     = (format_dropdown.value == "Audio (MP3)")
        for tf in url_inputs:
            tf.disabled = False

    # --- CALLBACKS CONECTADOS AO CORE.PY ---

    def on_status_change(msg: str, is_error: bool = False):
        def _apply():
            status_text.value = msg.upper()
            if is_error:
                status_text.color  = STATUS_ERR
                progress_bar.color = STATUS_ERR
            else:
                status_text.color  = CRIMSON_PRIMARY
                progress_bar.color = CRIMSON_PRIMARY
                percent_text.color = TEXT_PRIMARY
            page.update()

        run_on_ui(_apply)

    def on_progress_update(percent: float, eta: str, size_str: str, speed_str: str):
        def _apply():
            if progress_infinite_wrapper.visible:
                _show_bar(numeric=True)

            progress_bar.value = percent
            percent_text.value = f"{int(percent * 100)}%"
            percent_text.color = TEXT_PRIMARY
            details_text.value = f"SIZE: {size_str}   //   SPEED: {speed_str}   //   ETA: {eta}"
            page.update()

        run_on_ui(_apply)

    def on_download_complete():
        def _apply():
            status_text.value  = "EXTRACTION COMPLETE"
            status_text.color  = STATUS_OK
            percent_text.value = "100%"
            percent_text.color = STATUS_OK
            progress_bar.value = 1.0
            progress_bar.color = STATUS_OK
            details_text.value = "ALL TARGET STREAMS SAVED TO VAULT."
            _show_bar(numeric=True)
            page.update()

        run_on_ui(_apply)

    def on_task_finished(task_type: str, state: str, summary_msg: str):
        """Encerramento único e thread-safe do worker: garante unlock_ui() apenas ao fim do lote/scan."""
        def _apply():
            unlock_ui()

            if task_type == "download":
                if state == "success":
                    status_text.value  = "EXTRACTION COMPLETE"
                    status_text.color  = STATUS_OK
                    percent_text.value = "100%"
                    percent_text.color = STATUS_OK
                    progress_bar.value = 1.0
                    progress_bar.color = STATUS_OK
                    details_text.value = "ALL TARGET STREAMS SAVED TO VAULT."
                    _show_bar(numeric=True)
                    set_footer_state("EXTRACTION SAVED", STATUS_OK)
                    set_vault_highlight(True)
                    page.update()
                    _show_notification_sync(f"EXTRACTION COMPLETE: {summary_msg}", "OK")
                elif state == "partial":
                    status_text.value  = "PARTIAL EXTRACTION COMPLETED"
                    status_text.color  = STATUS_WARN
                    percent_text.value = "WARN"
                    percent_text.color = STATUS_WARN
                    progress_bar.value = 1.0
                    progress_bar.color = STATUS_WARN
                    details_text.value = summary_msg.upper()
                    _show_bar(numeric=True)
                    set_footer_state("PARTIAL EXTRACTION SAVED", STATUS_WARN)
                    set_vault_highlight(True)
                    page.update()
                    _show_notification_sync(f"PARTIAL EXTRACTION: {summary_msg}", "WARN")
                else:
                    status_text.color  = STATUS_ERR
                    progress_bar.color = STATUS_ERR
                    progress_bar.value = 0.0
                    percent_text.value = "ERROR"
                    percent_text.color = STATUS_ERR
                    details_text.value = "PIPELINE ABORTED // CHECK ACTIVITY LOG FOR DETAILS"
                    _show_bar(numeric=True)
                    set_footer_state("PIPELINE ERROR", STATUS_ERR)
                    set_vault_highlight(False)
                    page.update()
                    _show_notification_sync(f"EXTRACTION FAILED: {summary_msg[:80]}", "ERR")
            elif task_type == "scan":
                if state != "success":
                    status_text.value  = "SECURITY SCAN FAILED"
                    status_text.color  = STATUS_ERR
                    progress_bar.color = STATUS_ERR
                    progress_bar.value = 0.0
                    percent_text.value = "ERROR"
                    percent_text.color = STATUS_ERR
                    details_text.value = summary_msg.upper()
                    _show_bar(numeric=True)
                    set_footer_state("SCAN FAILED", STATUS_ERR)
                    page.update()
                    _show_notification_sync(summary_msg[:80], "ERR")
                else:
                    set_footer_state("ENGINE STANDBY", STATUS_OK)
                    page.update()

        run_on_ui(_apply)

    def on_analysis_complete(scan_data: dict):
        def _apply():
            scan_content = ft.Column(
                [
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.DNS_ROUNDED, color=CRIMSON_PRIMARY),
                        title=ft.Text("TARGET HOST", color=TEXT_MUTED, size=10, weight=ft.FontWeight.W_700),
                        subtitle=ft.Text(scan_data["domain"], color=TEXT_PRIMARY, size=13, weight=ft.FontWeight.W_600),
                    ),
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.ROUTER_ROUNDED, color=CRIMSON_PRIMARY),
                        title=ft.Text("PUBLIC IPv4", color=TEXT_MUTED, size=10, weight=ft.FontWeight.W_700),
                        subtitle=ft.Text(scan_data["ip"], color=TEXT_PRIMARY, size=13, weight=ft.FontWeight.W_600),
                    ),
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.STORAGE_ROUNDED, color=CRIMSON_PRIMARY),
                        title=ft.Text("EDGE / SERVER", color=TEXT_MUTED, size=10, weight=ft.FontWeight.W_700),
                        subtitle=ft.Text(scan_data["server"], color=TEXT_PRIMARY, size=13, weight=ft.FontWeight.W_600),
                    ),
                    ft.Container(height=10),
                    ft.Container(
                        content=ft.Text(
                            f"VERDICT: {scan_data['status']}",
                            size=12,
                            weight=ft.FontWeight.W_900,
                            color=TEXT_PRIMARY,
                        ),
                        bgcolor=scan_data["color"],
                        padding=12,
                        border_radius=RADIUS_CONTROL,
                        alignment=ft.Alignment(0, 0),
                    ),
                ],
                width=420,
                tight=True,
                spacing=2,
            )

            dlg = ft.AlertDialog(
                title=ft.Row(
                    [
                        ft.Icon(ft.Icons.SHIELD_ROUNDED, color=CRIMSON_PRIMARY, size=20),
                        ft.Text("FORENSIC TELEMETRY REPORT", color=TEXT_PRIMARY, size=14, weight=ft.FontWeight.W_800),
                    ],
                    spacing=8,
                ),
                content=scan_content,
                actions=[
                    ft.TextButton(
                        "CLOSE",
                        on_click=lambda _: page.pop_dialog(),
                        style=ft.ButtonStyle(color=TEXT_SECONDARY),
                    )
                ],
                bgcolor=BG_SURFACE,
                shape=ft.RoundedRectangleBorder(radius=RADIUS_CARD),
            )

            status_text.value  = "TELEMETRY SCAN COMPLETE"
            status_text.color  = STATUS_OK
            percent_text.value = "OK"
            percent_text.color = STATUS_OK
            progress_bar.value = 1.0
            progress_bar.color = STATUS_OK
            details_text.value = f"HOST: {scan_data['domain']}   //   VERDICT: {scan_data['status']}"
            _show_bar(numeric=True)
            page.update()
            page.show_dialog(dlg)

        run_on_ui(_apply)

    core = YoutubeDownloaderCore(
        on_status_change,
        on_progress_update,
        on_download_complete,
        on_analysis_complete,
        on_log=append_log,
        on_task_finished=on_task_finished,
    )

    # --- VALIDAÇÃO E HANDLERS DE CLIQUE ---

    def is_valid_url(url: str) -> bool:
        try:
            result = urllib.parse.urlparse(url)
            return all([result.scheme in ["http", "https"], result.netloc])
        except ValueError:
            return False

    def click_extract(e):
        urls = [str(tf.value).strip() for tf in url_inputs if tf.value and str(tf.value).strip()]
        if not urls:
            _append_log_sync("Validation failed: no target URL provided.", "WARN", do_update=True)
            _show_notification_sync("INPUT ERROR: Insert at least one target URL.", "ERR")
            return

        for u in urls:
            if not is_valid_url(u):
                _append_log_sync(f"Validation failed: malformed URL ({u[:45]}).", "WARN", do_update=True)
                _show_notification_sync(f"INVALID URL: {u[:35]}...", "ERR")
                return

        lock_ui()
        core.start_download(urls, quality_dropdown.value, format_dropdown.value)

    def click_scan(e):
        urls = [str(tf.value).strip() for tf in url_inputs if tf.value and str(tf.value).strip()]
        if not urls:
            _append_log_sync("Security scan aborted: no URL provided.", "WARN", do_update=True)
            _show_notification_sync("INPUT ERROR: Insert a link for security scanning.", "ERR")
            return

        first_url = urls[0]
        if not is_valid_url(first_url):
            _append_log_sync(f"Security scan aborted: malformed URL ({first_url[:45]}).", "WARN", do_update=True)
            _show_notification_sync("INPUT ERROR: Invalid URL format for scanning.", "ERR")
            return

        lock_ui()
        status_text.value = "PROBING REMOTE HOST HEADERS & DNS..."
        page.update()
        core.start_analysis(first_url)

    def click_open_vault(e):
        set_vault_highlight(False)
        if footer_status.value in ("EXTRACTION SAVED", "PARTIAL EXTRACTION SAVED"):
            set_footer_state("ENGINE STANDBY", STATUS_OK)
        page.update()
        core.open_download_folder()

    btn_scan.on_click    = click_scan
    btn_extract.on_click = click_extract
    btn_vault.on_click   = click_open_vault

    # --- WORKSPACE CENTRALIZADO (max_width=920, TIGHT VERTICAL + SCROLL SEGURO SE NECESSÁRIO) ---

    def _calc_workspace_width(raw_width=None) -> float:
        base = raw_width if raw_width else (page.width or page.window.width or 860)
        return max(min(float(base) - 56.0, float(MAX_WORKSPACE_WIDTH)), 660.0)

    def _estimated_content_height() -> float:
        # Altura estimada para 1 Link (~746px com margens); cresce para 3 links (~860px) ou 5-10 links (~875px)
        if current_batch_count >= 5:
            return 875.0
        if current_batch_count == 3:
            return 860.0
        return 746.0

    workspace_column = ft.Column(
        [
            hero_header,
            extractor_card,
            telemetry_deck,
            footer_bar,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        spacing=16,
        tight=True,
    )

    workspace = ft.Container(
        content=workspace_column,
        width=_calc_workspace_width(),
    )

    def sync_viewport_layout(raw_width=None, raw_height=None, do_update: bool = True):
        new_width = _calc_workspace_width(raw_width)
        h = float(raw_height) if raw_height else float(page.height or page.window.height or 760)
        needs_scroll = h < _estimated_content_height()

        changed = False
        if workspace.width != new_width:
            workspace.width = new_width
            changed = True

        target_scroll = ft.ScrollMode.AUTO if needs_scroll else None
        target_valign = ft.MainAxisAlignment.START if needs_scroll else ft.MainAxisAlignment.CENTER
        if page.scroll != target_scroll:
            page.scroll = target_scroll
            changed = True
        if page.vertical_alignment != target_valign:
            page.vertical_alignment = target_valign
            changed = True

        if do_update and changed:
            page.update()

    def on_page_resize(e: ft.PageResizeEvent):
        sync_viewport_layout(raw_width=e.width, raw_height=e.height, do_update=True)

    page.on_resize = on_page_resize
    sync_viewport_layout(do_update=False)
    page.add(workspace)


if __name__ == "__main__":
    assets_path = resource_path("assets")
    if hasattr(ft, "run"):
        ft.run(main, assets_dir=assets_path)
    else:
        ft.app(target=main, assets_dir=assets_path)
