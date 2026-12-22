from .cartelle import ModuloCartelle
from .browser import ModuloBrowser
from .email import ModuloEmail
from .aspetto import ModuloAspetto
from .app import ModuloApp
from .impostazioni_app import ModuloImpostazioniApp
from .profilo_completo import ModuloProfiloCompleto


def tutti():
    """Ordine in cui compaiono nella procedura guidata."""
    return [ModuloProfiloCompleto(), ModuloCartelle(), ModuloBrowser(), ModuloEmail(), ModuloAspetto(), ModuloApp(),
            ModuloImpostazioniApp()]
