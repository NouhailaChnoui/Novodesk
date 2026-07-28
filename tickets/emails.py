
import logging

from django.conf import settings
from django.core.mail import send_mail as django_send_mail

logger = logging.getLogger("tickets.emails")


def _envoyer(subject, message, recipient_list, html_message=None):
    if not recipient_list or not any(recipient_list):
        logger.warning("Email non envoyé : aucune adresse destinataire (%s)", subject)
        return False
    try:
        django_send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipient_list,
            html_message=html_message,
            fail_silently=False,
        )
        return True
    except Exception:
        logger.exception("Échec de l'envoi de l'email : %s", subject)
        return False


def envoyer_email_notification(destinataire, sujet, message, ticket=None):
    """Email générique associé à une notification applicative."""
    corps = message
    if ticket is not None:
        corps = f"{message}\n\nTicket concerné : #{ticket.id} - {ticket.titre}"
    corps += "\n\n— NovoDesk, ne pas répondre à cet email."
    return _envoyer(
        subject=f"[NovoDesk] {sujet}",
        message=corps,
        recipient_list=[destinataire.email],
    )


def envoyer_email_bienvenue(user, mot_de_passe, lien_connexion):
    sujet = "Bienvenue sur NovoDesk — vos identifiants de connexion"
    corps = (
        f"Bonjour {user.first_name or user.username},\n\n"
        "Un compte vient d'être créé pour vous sur la plateforme NovoDesk.\n\n"
        f"Nom d'utilisateur : {user.username}\n"
        f"Mot de passe temporaire : {mot_de_passe}\n"
        f"Lien de connexion : {lien_connexion}\n\n"
        "Nous vous recommandons de changer votre mot de passe dès votre première "
        "connexion, depuis la page « Mon profil ».\n\n"
        "— NovoDesk, ne pas répondre à cet email."
    )
    return _envoyer(subject=sujet, message=corps, recipient_list=[user.email])


def envoyer_email_reset_password(user, lien_reset):
    sujet = "Réinitialisation de votre mot de passe NovoDesk"
    corps = (
        f"Bonjour {user.first_name or user.username},\n\n"
        "Vous avez demandé la réinitialisation de votre mot de passe sur NovoDesk.\n\n"
        f"Cliquez sur ce lien pour choisir un nouveau mot de passe :\n{lien_reset}\n\n"
        "Ce lien est à usage unique. Si vous n'êtes pas à l'origine de cette demande, "
        "ignorez simplement cet email : votre mot de passe restera inchangé.\n\n"
        "— NovoDesk, ne pas répondre à cet email."
    )
    return _envoyer(subject=sujet, message=corps, recipient_list=[user.email])
