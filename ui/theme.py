import flet as ft

# Apple System Colors
APPLE_BG_LIGHT = "#F5F5F7"
APPLE_BG_DARK = "#1C1C1E"
APPLE_WHITE = "#FFFFFF"
APPLE_BLUE = "#007AFF"
APPLE_GRAY = "#8E8E93"
APPLE_GRAY_LIGHT = "#E5E5EA"
APPLE_GRAY_DARK = "#2C2C2E"

# Glassmorphism Styles
GLASS_OPACITY = 0.85
BLUR_EFFECT = 20

def get_theme(mode: str = "dark"):
    is_dark = mode == "dark"
    return ft.Theme(
        color_scheme=ft.ColorScheme(
            background=APPLE_BG_DARK if is_dark else APPLE_BG_LIGHT,
            surface=APPLE_GRAY_DARK if is_dark else APPLE_WHITE,
            primary=APPLE_BLUE,
            on_background=APPLE_WHITE if is_dark else "#000000",
            on_surface=APPLE_WHITE if is_dark else "#000000",
        ),
        font_family="SF Pro Display", # Будет использоваться системный шрифт, если SF Pro не установлен
        use_material3=True,
        visual_density=ft.ThemeVisualDensity.COMFORTABLE,
    )

class AppleCard(ft.Container):
    def __init__(self, content, padding=20, width=None, height=None, on_click=None, expand=False):
        super().__init__(
            content=content,
            padding=padding,
            width=width,
            height=height,
            border_radius=16,
            bgcolor=ft.colors.with_opacity(0.6, APPLE_GRAY_DARK),
            blur=ft.Blur(10, 10, ft.BlurTileMode.MIRROR),
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=20,
                color=ft.colors.with_opacity(0.1, "#000000"),
                offset=ft.Offset(0, 10),
            ),
            animate=ft.animation.Animation(300, ft.AnimationCurve.EASE_OUT),
            on_click=on_click,
            expand=expand,
        )

class AppleButton(ft.Container):
    def __init__(self, text, icon=None, on_click=None, primary=True):
        content_controls = []
        if icon:
            content_controls.append(ft.Icon(icon, size=18, color=APPLE_WHITE if primary else APPLE_BLUE))
        if text:
            content_controls.append(ft.Text(text, size=15, weight=ft.FontWeight.W_600, color=APPLE_WHITE if primary else APPLE_BLUE))
            
        super().__init__(
            content=ft.Row(
                content_controls,
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8
            ),
            padding=ft.padding.symmetric(horizontal=20, vertical=12),
            border_radius=12,
            bgcolor=APPLE_BLUE if primary else ft.colors.TRANSPARENT,
            border=ft.border.all(1, APPLE_BLUE) if not primary else None,
            on_click=on_click,
            animate_scale=ft.animation.Animation(100, ft.AnimationCurve.EASE_OUT),
            on_hover=self.on_hover_animate
        )
    
    def on_hover_animate(self, e):
        self.scale = 1.02 if e.data == "true" else 1.0
        self.update()
