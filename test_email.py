import os
import django
from django.utils import timezone

# Configuration de Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Pfe.settings')
django.setup()

from exam.models import ExamReport
from account.models import TeacherProfile, StudentProfile

print("Début du test d'envoi d'email...")

try:
    # Créez un rapport de test
    teacher = TeacherProfile.objects.first()
    if not teacher:
        raise Exception("Aucun professeur trouvé dans la base de données")
    
    student = StudentProfile.objects.first()
    if not student:
        raise Exception("Aucun étudiant trouvé dans la base de données")
    
    exam = teacher.exam_set.first()
    if not exam:
        raise Exception("Aucun examen créé par ce professeur")

    print(f"Création du rapport pour {student} sur {exam}...")
    
    report = ExamReport.objects.create(
        exam=exam,
        student=student,
        end_time=timezone.now(),
        multiple_faces=3,
        face_not_recognized=2,
        no_face_detected=1,
        looking_away=5,
        audio_detected=2,
        electronic_device=0,
        book_detected=1
    )

    print("Calcul du score de suspicion et envoi d'email...")
    report.calculate_suspicion_score()
    print("Test terminé avec succès! Vérifiez la boîte mail du professeur.")

except Exception as e:
    print(f"ERREUR: {str(e)}")