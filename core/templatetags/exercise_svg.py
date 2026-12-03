from django import template
from django.utils.safestring import mark_safe

register = template.Library()

_SVG_HEADER = '<svg viewBox="0 0 120 90" class="ex-svg" role="img" aria-hidden="true">'
_SVG_FLOOR = '<line x1="10" y1="78" x2="110" y2="78" stroke="#cbd5e1" stroke-width="2" stroke-linecap="round"/>'
_SVG_FOOTER = '</svg>'

_FIGURES = {
    'squat': (
        '<circle cx="52" cy="20" r="7" fill="#111827"/>'
        '<path d="M52 27 L46 47 L66 52 L64 76" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M49 32 L32 36" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round"/>'
        '<path d="M84 30 L84 48 M79 43 L84 48 L89 43" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'pushup': (
        '<circle cx="88" cy="40" r="6.5" fill="#111827"/>'
        '<path d="M24 68 L82 48" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round"/>'
        '<path d="M76 50 L74 76" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round"/>'
        '<path d="M45 36 L45 50 M40 45 L45 50 L50 45" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'press': (
        '<circle cx="55" cy="22" r="7" fill="#111827"/>'
        '<path d="M55 29 L55 54 L46 76 M55 54 L64 76" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M41 36 L41 18 M69 36 L69 18" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round"/>'
        '<rect x="35" y="13" width="12" height="5" rx="2" fill="#2563eb"/>'
        '<rect x="63" y="13" width="12" height="5" rx="2" fill="#2563eb"/>'
        '<path d="M88 38 L88 18 M83 23 L88 18 L93 23" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'row': (
        '<circle cx="78" cy="30" r="6.5" fill="#111827"/>'
        '<path d="M36 76 L46 50 L72 34" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M46 50 L54 76" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round"/>'
        '<path d="M68 37 L64 56" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round"/>'
        '<rect x="58" y="56" width="12" height="5" rx="2" fill="#2563eb"/>'
        '<path d="M84 56 L84 40 M79 45 L84 40 L89 45" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'deadlift': (
        '<circle cx="76" cy="28" r="6.5" fill="#111827"/>'
        '<path d="M44 76 L48 50 L70 33" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M68 36 L68 62" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round"/>'
        '<rect x="62" y="62" width="12" height="5" rx="2" fill="#2563eb"/>'
        '<path d="M30 42 C32 32 42 28 50 30" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round"/>'
    ),
    'lunge': (
        '<circle cx="56" cy="18" r="6.5" fill="#111827"/>'
        '<path d="M56 25 L56 48" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round"/>'
        '<path d="M56 48 L76 52 L76 76" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M56 48 L40 66 L26 66" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M92 38 L92 56 M87 51 L92 56 L97 51" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'bridge': (
        '<circle cx="26" cy="68" r="6.5" fill="#111827"/>'
        '<path d="M33 70 L60 48 L80 54 L80 76" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M60 30 L60 44 M55 35 L60 30 L65 35" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'plank': (
        '<circle cx="88" cy="48" r="6.5" fill="#111827"/>'
        '<path d="M22 72 L82 52" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round"/>'
        '<path d="M78 54 L76 74 L86 74" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<line x1="40" y1="42" x2="66" y2="42" stroke="#10b981" stroke-width="3" stroke-linecap="round"/>'
    ),
    'crunch': (
        '<circle cx="38" cy="48" r="6.5" fill="#111827"/>'
        '<path d="M44 54 L56 70 L76 54 L92 64" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M40 42 L56 42" fill="none" stroke="#111827" stroke-width="3.5" stroke-linecap="round"/>'
        '<path d="M52 34 C60 30 68 34 72 42" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round"/>'
    ),
    'mountain_climber': (
        '<circle cx="86" cy="40" r="6.5" fill="#111827"/>'
        '<path d="M24 72 L80 46" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round"/>'
        '<path d="M76 48 L74 76" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round"/>'
        '<path d="M46 62 L62 56 L54 74" fill="none" stroke="#10b981" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M44 48 L62 48 M57 43 L62 48 L57 53" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'leg_raise': (
        '<circle cx="24" cy="68" r="6.5" fill="#111827"/>'
        '<path d="M31 72 L62 72 L76 32" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M84 48 L88 26 M82 31 L88 26 L93 32" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    'arms': (
        '<circle cx="56" cy="22" r="7" fill="#111827"/>'
        '<path d="M56 29 L56 56 L48 76 M56 56 L64 76" fill="none" stroke="#111827" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M45 34 L42 50 L54 42" fill="none" stroke="#111827" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M74 48 C78 40 78 32 72 28" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round"/>'
    ),
}


@register.simple_tag
def exercise_diagram(svg_key: str):
    """Renderiza una ilustración SVG clara de la postura y dirección del movimiento."""
    body = _FIGURES.get(svg_key, _FIGURES['squat'])
    return mark_safe(f'{_SVG_HEADER}{_SVG_FLOOR}{body}{_SVG_FOOTER}')
