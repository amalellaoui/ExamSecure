from django.db import models
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser, PermissionsMixin
from django.utils.translation import gettext_lazy as _
from django.db.models.signals import post_save
from django.dispatch import receiver

# Custom user manager
class MyUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        # Vérification des informations de base pour la création de l'utilisateur
        if not email:
            raise ValueError('L\'email doit être défini')
        if not password:
            raise ValueError('Le mot de passe doit être défini')

        extra_fields.setdefault('is_teacher', False)  # Valeur par défaut pour un utilisateur étudiant
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        # Paramètres par défaut pour le super utilisateur
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_teacher', True)

        if not extra_fields.get('is_staff'):
            raise ValueError('Le superutilisateur doit avoir is_staff=True.')
        if not extra_fields.get('is_superuser'):
            raise ValueError('Le superutilisateur doit avoir is_superuser=True.')
        return self.create_user(email, password, **extra_fields)


# Modèle d'utilisateur personnalisé
class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, null=False)
    is_staff = models.BooleanField(_('Statut du personnel'), default=False, help_text=_('Désigne si l\'utilisateur peut se connecter à l\'administration.'))
    is_superuser = models.BooleanField(_('Statut super utilisateur'), default=False)
    is_active = models.BooleanField(_('Actif'), default=True, help_text=_('Désigne si cet utilisateur est actif.'))
    is_teacher = models.BooleanField(_('Type d\'utilisateur (étudiant ou professeur)'), default=False, help_text=_('Désigne si l\'utilisateur est un étudiant ou un professeur.'))

    USERNAME_FIELD = 'email'  # Utilisation de l'email comme identifiant
    REQUIRED_FIELDS = []  # Aucun champ supplémentaire nécessaire lors de la création d'un utilisateur

    objects = MyUserManager()

    def __str__(self):
        return self.email

    def get_full_name(self):
        return self.email

    def get_short_name(self):
        return self.email


# Profil d'étudiant
class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, related_name='Student')
    cne = models.CharField(unique=True, null=True, max_length=45)  # CNE unique pour l'étudiant
    first_name = models.CharField(max_length=50, null=True)
    last_name = models.CharField(max_length=50, null=True)
    image = models.ImageField(upload_to='account/images')  # Photo de profil

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


# Profil de professeur
class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True, related_name='Teacher')
    first_name = models.CharField(max_length=50, null=True)
    last_name = models.CharField(max_length=50, null=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


# Signal pour créer un profil d'étudiant ou de professeur après la création d'un utilisateur
@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        if instance.is_teacher:
            TeacherProfile.objects.create(user=instance)  # Crée un profil professeur
        else:
            StudentProfile.objects.create(user=instance)  # Crée un profil étudiant
