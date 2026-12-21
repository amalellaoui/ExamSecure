from django.contrib import messages
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render, get_object_or_404
from rest_framework import generics
from exam.models import Exam, Question, Note, ExamReport
from account.models import StudentProfile, TeacherProfile
import random
import json
from django.utils import timezone
import base64
import os
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
import time

def generateCode(length):
    characters = 'abcdefghijklmnopqrstuvwxyz0123456789'
    code = ''
    while length > 0:
        upper = random.choice([True, False])
        char = random.choice(characters)
        if upper and not char.isdigit():
            code += char.upper()
        else:
            code += char
        length -= 1
    return code

def createExam(request):
    if request.method == 'POST':
        while True:
            code = generateCode(14)
            if not Exam.objects.filter(code=code).exists():
                break
        name_exam = request.POST['exam']
        number_of_questions = int(request.POST['number_of_questions'])
        
        if len(name_exam.strip()):
            if not Exam.objects.filter(title=name_exam).exists():
                teacher = TeacherProfile.objects.get(user=request.user)
                exam = Exam.objects.create(
                    title=name_exam, 
                    creator=teacher, 
                    code=code,
                    number_of_questions=number_of_questions
                )
                return render(request, 'exam/createquestion.html', {
                    'idexam': exam.id,
                    'total_questions': number_of_questions,
                    'questions_added': 0
                })
            else:
                messages.error(request, 'Ce nom existe déjà')
        else:
            messages.error(request, 'Vous avez entré un nom vide')
        return render(request, 'exam/createexam.html')
    else:
        return render(request, 'exam/createexam.html')

def createQuestion(request, idexam):
    if request.method == 'POST':
        question_text = request.POST['question']
        A = request.POST['A']
        B = request.POST['B']
        C = request.POST['C']
        D = request.POST['D']
        answer = request.POST['answer']
        exam = Exam.objects.get(id=idexam)
        if all([A, B, C, D]):
            question = Question.objects.create(
                exam=exam, question=question_text, ch1=A, ch2=B, ch3=C, ch4=D, correct=answer
            )
            questions_added = Question.objects.filter(exam=exam).count()
            return render(request, 'exam/createquestion.html', {
                'idexam': idexam,
                'total_questions': exam.number_of_questions,
                'questions_added': questions_added
            })
        else:
            messages.error(request, "Un des champs est vide.")
            return redirect('loginuser')
    return render(request, 'exam/createexam.html')

def createQ(request, idexam):
    if request.method == "POST":
        question_text = request.POST['question']
        A = request.POST['answerA']
        B = request.POST['answerB']
        C = request.POST['answerC']
        D = request.POST['answerD']
        answer = request.POST['correctAnswer']
        exam = Exam.objects.get(id=idexam)
        if all([A, B, C, D]):
            question = Question.objects.create(
                exam=exam, question=question_text, ch1=A, ch2=B, ch3=C, ch4=D, correct=answer
            )
            count = Question.objects.filter(exam=exam).count()
            return JsonResponse({
                'success': 'Question ajoutée avec succès',
                'idexam': idexam, 
                'count': count,
                'total_questions': exam.number_of_questions
            })
        else:
            return JsonResponse({'error': 'Tous les champs doivent être remplis'}, status=400)
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def cancel_exam(request, idexam):
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        exam = Exam.objects.get(id=idexam)
        exam.delete()
        return JsonResponse({"message": 'Exam supprimé avec succès'})
    return JsonResponse({'error': 'Requête invalide'}, status=400)

def cancelExam(request, idexam):
    exam = Exam.objects.get(id=idexam)
    exam.delete()
    return redirect('home')

class QuestionList(generics.ListAPIView):
    serializer_class = 'ExamSerializer'

    def get_queryset(self):
        exam = Exam.objects.get(id=self.kwargs['idexam'])
        return Question.objects.filter(exam=exam)

def get_exam(request, pk):
    if request.method == "GET":
        try:
            exam = Exam.objects.get(id=pk)
            questions = Question.objects.filter(exam=exam)
            questions_list = []
            
            for question in questions:
                questions_list.append({
                    'id': question.id,
                    'question': question.question,
                    'a': question.ch1,
                    'b': question.ch2,
                    'c': question.ch3,
                    'd': question.ch4,
                    'correct': question.correct
                })
            
            return JsonResponse({'data': questions_list})
            
        except Exam.DoesNotExist:
            return JsonResponse({'error': 'Exam not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)

def listDesExams(request):
    try:
        teacher = TeacherProfile.objects.get(user=request.user)
        exams = Exam.objects.filter(creator=teacher)
        context = {"exams": exams}
        return render(request, 'exam/listDesExams.html', context)
    except TeacherProfile.DoesNotExist:
        messages.error(request, "Aucun profil d'enseignant trouvé.")
        return redirect('home')

def listDesNotes(request):
    student = StudentProfile.objects.get(user=request.user)
    notes = Note.objects.filter(etudiant=student)
    context = {"notes": notes}
    return render(request, 'note/listDesNotes.html', context)

def EntrerCode(request):
    return render(request, 'exam/enterCodeExam.html')

def getExam(request):
    if request.method == "POST":
        examCode = request.POST["code"]
        try:
            exam = Exam.objects.get(code=examCode)
            student = StudentProfile.objects.get(user=request.user)
            
            # Vérifier si l'étudiant a déjà une note pour cet examen
            if Note.objects.filter(exam=exam, etudiant=student).exists():
                return HttpResponse(
                    '<h2>Vous avez déjà passé cet examen</h2>'
                    '<a href="/">Retour</a>'
                )
            
            # Vérifier que toutes les questions ont été créées
            if exam.number_of_questions > 0 and exam.question_set.count() < exam.number_of_questions:
                return HttpResponse(
                    f'<h2>L\'examen n\'est pas complet ({exam.question_set.count()}/{exam.number_of_questions} questions créées)</h2>'
                    '<a href="/">Retour</a>'
                )
            
            return render(request, 'exam/passerExam.html', {
                'code': exam.id,
                'imageUrl': student.image,
                'name': str(student),
                'idStudent': student.pk
            })
        except Exam.DoesNotExist:
            return HttpResponse(
                f'<h2>Aucun Examen avec ce code: {examCode}</h2>'
                '<a href="/">Retour</a>'
            )
    return HttpResponse('Méthode non supportée.')
def creerNote(request):
    if request.method == "POST":
        try:
            # Récupération des paramètres de base
            idExam = request.POST.get('idExam')
            idStudent = request.POST.get('idStudent')
            
            if not idExam or not idStudent:
                return JsonResponse({
                    'error': 'Paramètres manquants (idExam ou idStudent)',
                    'missing_params': True
                }, status=400)

            # Récupération des objets
            exam = Exam.objects.get(pk=idExam)
            student = StudentProfile.objects.get(pk=idStudent)
            questions = Question.objects.filter(exam=exam)

            # Vérification de l'existence des questions
            total_questions = exam.number_of_questions if exam.number_of_questions > 0 else questions.count()
            if questions.count() < total_questions:
                return JsonResponse({
                    'error': f"L'examen n'est pas complet ({questions.count()}/{total_questions} questions créées)",
                    'exam_complete': False
                }, status=400)

            # Nouveau: Récupération des réponses dans les deux formats possibles
            answers = {}
            for key, value in request.POST.items():
                if key.startswith('answer_'):
                    question_id = key.split('_')[1]
                    answers[question_id] = value.strip().lower()
                elif key.startswith('answers[') and key.endswith(']'):
                    question_id = key[8:-1]  # Extrait l'ID entre crochets
                    answers[question_id] = value.strip().lower()

            # Vérification du nombre de réponses
            if len(answers) < total_questions:
                return JsonResponse({
                    'error': f"Vous n'avez pas répondu à toutes les questions ({len(answers)}/{total_questions})",
                    'all_answered': False
                }, status=400)

            # Calcul des bonnes réponses
            correct_count = 0
            for question in questions:
                student_answer = answers.get(str(question.id))
                if student_answer and student_answer == question.correct.strip().lower():
                    correct_count += 1

            # Calcul de la note
            if total_questions == 0:
                return JsonResponse({'error': 'Aucune question trouvée pour cet examen'}, status=400)

            final_note = (correct_count / total_questions) * 20
            final_note = round(final_note, 2)

            # Création/mise à jour de la note
            note, created = Note.objects.update_or_create(
                exam=exam,
                etudiant=student,
                defaults={'note': final_note}
            )

            # Association au rapport d'examen si existant
            try:
                report = ExamReport.objects.filter(exam=exam, student=student).latest('start_time')
                report.note = note
                report.save()
            except ExamReport.DoesNotExist:
                pass

            return JsonResponse({
                'success': True,
                'note': final_note,
                'exam_id': exam.id,
                'redirect_url': f'/exam_results/{exam.id}/',
                'correct': correct_count,
                'total': total_questions
            })

        except Exam.DoesNotExist:
            return JsonResponse({'error': 'Examen non trouvé'}, status=404)
        except StudentProfile.DoesNotExist:
            return JsonResponse({'error': 'Étudiant non trouvé'}, status=404)
        except Exception as e:
            # Log complet de l'erreur pour débogage
            import traceback
            traceback.print_exc()
            return JsonResponse({
                'error': f"Erreur serveur: {str(e)}",
                'trace': traceback.format_exc()
            }, status=500)

    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def bodyExam(request, pk):
    exam = Exam.objects.get(pk=pk)
    context = {
        'examId': exam.pk,
        'examName': exam.title,
        'examCode': exam.code,
        'questions_count': exam.question_set.count(),
        'expected_questions': exam.number_of_questions
    }
    return render(request, 'exam/examBody.html', context)

def start_exam_report(request):
    if request.method == 'POST':
        exam_id = request.POST.get('exam_id')
        student_id = request.POST.get('student_id')
        
        try:
            exam = Exam.objects.get(pk=exam_id)
            student = StudentProfile.objects.get(pk=student_id)
            
            report = ExamReport.objects.create(
                exam=exam,
                student=student
            )
            
            return JsonResponse({
                'success': True,
                'report_id': report.id
            })
        
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)

def save_screenshot(request):
    if request.method == 'POST':
        report_id = request.POST.get('report_id')
        image_data = request.POST.get('image_data')
        description = request.POST.get('description', 'Suspicious activity detected')
        
        try:
            report = ExamReport.objects.get(pk=report_id)
            
            img_data = base64.b64decode(image_data.split(',')[1])
            filename = f"screenshots/report_{report_id}_{len(report.screenshots)}.png"
            filepath = os.path.join(settings.MEDIA_ROOT, filename)
            
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, 'wb') as f:
                f.write(img_data)
            
            report.screenshots.append({
                'path': filename,
                'time': timezone.now().strftime("%H:%M:%S"),
                'description': description
            })
            report.save()
            
            return JsonResponse({'success': True})
        
        except ExamReport.DoesNotExist:
            return JsonResponse({'error': 'Report not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)

def end_exam_report(request):
    if request.method == 'POST':
        report_id = request.POST.get('report_id')
        counts = request.POST.get('counts')
        
        try:
            report = ExamReport.objects.get(pk=report_id)
            counts_data = json.loads(counts)
            
            report.end_time = timezone.now()
            report.multiple_faces = counts_data.get('multiFaces', 0)
            report.face_not_recognized = counts_data.get('detectAnotherFace', 0)
            report.no_face_detected = counts_data.get('noFace', 0)
            report.looking_away = counts_data.get('lookingAwayCount', 0)
            report.audio_detected = counts_data.get('audioSuspicionLevel', 0)
            report.electronic_device = counts_data.get('electronicDeviceCount', 0)
            report.book_detected = counts_data.get('bookCount', 0)
            report.orientation_changes = counts_data.get('orientationChanges', 0)
            report.browser_changed = counts_data.get('browserChanged', False)
            
            report.calculate_suspicion_score()
            report.save()
            
            return JsonResponse({
                'success': True,
                'report_id': report.id,
                'end_time': report.end_time.isoformat()
            })
        
        except Exception as e:
            print("Error in end_exam_report:", str(e))
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method'}, status=400)

def view_report(request, report_id):
    try:
        report = ExamReport.objects.get(pk=report_id)
        
        # Récupérer la note associée à cet examen et étudiant
        try:
            note = Note.objects.get(exam=report.exam, etudiant=report.student)
            report.note = note
            report.save()
        except Note.DoesNotExist:
            note = None
        
        if report.end_time:
            duration = (report.end_time - report.start_time).total_seconds() / 60
            duration = round(duration, 1)
        else:
            duration = 0
        
        return render(request, 'exam/report_template.html', {
            'report': report,
            'duration': duration,
            'note': note  # Passer la note au template
        })
    
    except ExamReport.DoesNotExist:
        return HttpResponse("Rapport non trouvé", status=404)

def list_reports(request):
    if not request.user.is_teacher:
        return HttpResponseForbidden("Accès réservé aux enseignants")
    
    teacher = TeacherProfile.objects.get(user=request.user)
    exams = Exam.objects.filter(creator=teacher)
    reports = ExamReport.objects.filter(exam__in=exams).select_related('student', 'exam').order_by('-start_time')
    
    return render(request, 'exam/report_list.html', {
        'reports': reports
    })

def exam_results(request, exam_id):
    try:
        exam = Exam.objects.get(pk=exam_id)
        student = StudentProfile.objects.get(user=request.user)
        note = Note.objects.get(exam=exam, etudiant=student)
        
        # Ne pas vérifier le rapport pour l'affichage des résultats
        return render(request, 'exam/exam_results.html', {
            'exam': exam,
            'note': note,
            'student': student,
            'total_questions': exam.number_of_questions,
            'percentage': (note.note / 20) * 100,
            'is_passed': note.note >= 10
        })
        
    except Note.DoesNotExist:
        return HttpResponse("Note non trouvée", status=404)
    except Exception as e:
        print(f"Error in exam_results: {str(e)}")
        return HttpResponse("Une erreur est survenue", status=500)

@csrf_exempt
def delete_report(request, report_id):
    if request.method == 'POST':
        try:
            report = get_object_or_404(ExamReport, pk=report_id)
            report.delete()
            return JsonResponse({'success': True})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'}, status=405)

@csrf_exempt
def delete_selected_reports(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            report_ids = data.get('report_ids', [])
            
            if not report_ids:
                return JsonResponse({'success': False, 'error': 'Aucun rapport sélectionné.'}, status=400)
            
            reports_to_delete = ExamReport.objects.filter(pk__in=report_ids)
            deleted_count, _ = reports_to_delete.delete()
            return JsonResponse({'success': True, 'deleted_count': deleted_count})
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Requête JSON invalide.'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=500)
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'}, status=405)

def edit_exam(request, exam_id):
    exam = get_object_or_404(Exam, id=exam_id)
    
    # Vérifier que l'utilisateur est bien le créateur de l'examen
    if not request.user.is_teacher or exam.creator.user != request.user:
        return HttpResponseForbidden("Vous n'êtes pas autorisé à modifier cet examen")
    
    if request.method == 'POST':
        # Mettre à jour les informations de base de l'examen
        new_title = request.POST.get('exam_title')
        if new_title and new_title != exam.title:
            exam.title = new_title
            exam.save()
        
        # Traitement des questions existantes
        questions = exam.question_set.all()
        for question in questions:
            question_id = str(question.id)
            question_text = request.POST.get(f'question_{question_id}')
            ch1 = request.POST.get(f'A_{question_id}')
            ch2 = request.POST.get(f'B_{question_id}')
            ch3 = request.POST.get(f'C_{question_id}')
            ch4 = request.POST.get(f'D_{question_id}')
            correct = request.POST.get(f'correct_{question_id}')
            
            if all([question_text, ch1, ch2, ch3, ch4, correct]):
                question.question = question_text
                question.ch1 = ch1
                question.ch2 = ch2
                question.ch3 = ch3
                question.ch4 = ch4
                question.correct = correct
                question.save()
        
        # Ajout de nouvelles questions si nécessaire
        new_questions = int(request.POST.get('new_questions', 0))
        if new_questions > 0:
            exam.number_of_questions += new_questions
            exam.save()
            return redirect('edit_exam', exam_id=exam.id)
        
        messages.success(request, "L'examen a été mis à jour avec succès")
        return redirect('listDesExams')
    
    # Pour GET, afficher le formulaire d'édition
    questions = exam.question_set.all()
    return render(request, 'exam/edit_exam.html', {
        'exam': exam,
        'questions': questions,
        'remaining_questions': exam.number_of_questions - questions.count()
    })