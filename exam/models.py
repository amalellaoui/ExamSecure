from django.db import models
from account.models import StudentProfile, TeacherProfile
# Create your models here.
# how exam class look in data base
class Exam(models.Model):
    title = models.CharField(max_length=64)
    creator = models.ForeignKey(TeacherProfile, on_delete=models.CASCADE, null=True)
    code = models.CharField(unique=True, max_length=64)
    number_of_questions = models.PositiveIntegerField(default=0)  # Ajoutez ce champ
    
    def __str__(self):
        return self.title
        
    def nbrQuestions(self):
        return self.question_set.all().count()


class Question(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE,null=True)
    question = models.CharField(max_length = 250,blank=True)
    ch1 = models.CharField(max_length=250,blank=True)
    ch2 = models.CharField(max_length=250,blank=True)
    ch3 = models.CharField(max_length=250,blank=True)
    ch4 = models.CharField(max_length=250,blank=True)
    correct = models.CharField(max_length=1,blank=True)

    def __str__(self):
        return self.question

class Note(models.Model):
    exam = models.ForeignKey(Exam,on_delete=models.CASCADE)
    etudiant = models.ForeignKey(StudentProfile,on_delete=models.CASCADE)
    note = models.FloatField(default=0)
    def __str__(self):
        return self.etudiant.__str__()
    @property
    def nomEtudiant(self):
        return self.etudiant.__str__()
    @property
    def nomExam(self):
        return self.exam.title
class ExamReport(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE)
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    note = models.ForeignKey(Note, on_delete=models.SET_NULL, null=True, blank=True)
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    multiple_faces = models.IntegerField(default=0)
    face_not_recognized = models.IntegerField(default=0)
    no_face_detected = models.IntegerField(default=0)
    looking_away = models.IntegerField(default=0)
    audio_detected = models.IntegerField(default=0)
    electronic_device = models.IntegerField(default=0)
    book_detected = models.IntegerField(default=0)
    suspicion_score = models.FloatField(default=0)
    screenshots = models.JSONField(default=list)
    orientation_changes = models.IntegerField(default=0)
    browser_changed = models.BooleanField(default=False)

    def __str__(self):
        return f"Report for {self.student} - {self.exam}"

    def calculate_suspicion_score(self):
        total_events = (self.multiple_faces + self.face_not_recognized + 
                        self.no_face_detected + self.looking_away + 
                        self.audio_detected + self.electronic_device + 
                        self.book_detected)
        
        if total_events == 0:
            return 0
            
        weights = {
            'multiple_faces': 0.25,
            'face_not_recognized': 0.2,
            'electronic_device': 0.2,
            'book_detected': 0.15,
            'audio_detected': 0.1,
            'looking_away': 0.05,
            'no_face_detected': 0.05
        }
        
        weighted_score = (
            self.multiple_faces * weights['multiple_faces'] +
            self.face_not_recognized * weights['face_not_recognized'] +
            self.electronic_device * weights['electronic_device'] +
            self.book_detected * weights['book_detected'] +
            self.audio_detected * weights['audio_detected'] +
            self.looking_away * weights['looking_away'] +
            self.no_face_detected * weights['no_face_detected']
        )
        
        self.suspicion_score = min(100, weighted_score * 10)
        self.save()
        return self.suspicion_score