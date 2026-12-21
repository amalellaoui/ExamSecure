from django.contrib import admin
from django.urls import path
from Pfe import settings
from django.contrib.staticfiles.urls import static, staticfiles_urlpatterns
from account import views
from exam.views import (EntrerCode, bodyExam, cancelExam, createExam, createQuestion, 
                        QuestionList, createQ, cancel_exam, creerNote, get_exam,
                        listDesExams, listDesNotes, getExam, start_exam_report,
                        save_screenshot, end_exam_report, view_report, list_reports,
                        exam_results, delete_report, delete_selected_reports) # Import the new views
from exam.views import edit_exam

urlpatterns = [
    path('admin/', admin.site.urls, name='admin'),
    path('', views.home, name="home"),
    path('signup/', views.signupuser, name='signupuser'),
    path('login/', views.loginuser, name='loginuser'),
    path('signup/student', views.studentreg, name='studentreg'),
    path('signup/teacher', views.teacherreg, name='teacherreg'),
    path('logout', views.logoutuser, name="logoutuser"),
    path('createexam', createExam, name="createExam"),
    path('createexam/<int:idexam>', createQuestion, name='createQuestion'),
    path('createQuestion/<int:idexam>', createQ),
    path('cancel-exam/<int:idexam>', cancel_exam),
    path('cancel/', cancelExam, name='cancel'),
    path('api/exam/<int:idexam>', QuestionList.as_view()),
    path('get-exam/<int:pk>', get_exam),
    path('listDesExams/', listDesExams, name='listDesExams'),
    path('listDesNotes/', listDesNotes, name='listDesNotes'),
    path('enterCodeExam/', EntrerCode, name="enterCode"),
    path('passerExam/', getExam, name='passerExam'),
    path('creerNote/', creerNote, name='creerNote'),
    path('exam/<int:pk>', bodyExam, name="exam"),
    path('exam_results/<int:exam_id>/', exam_results, name='exam_results'),
    
    # URLs for the report system
    path('start_exam_report/', start_exam_report, name='start_exam_report'),
    path('save_screenshot/', save_screenshot, name='save_screenshot'),
    path('end_exam_report/', end_exam_report, name='end_exam_report'),
    path('view_report/<int:report_id>/', view_report, name='view_report'),
    path('reports/', list_reports, name='list_reports'),
    
    # New URLs for deleting reports
    path('delete-report/<int:report_id>/', delete_report, name='delete_report'),
    path('delete-reports/', delete_selected_reports, name='delete_selected_reports'),
    
    path('edit-exam/<int:exam_id>/', edit_exam, name='edit_exam'),
]

urlpatterns += staticfiles_urlpatterns()
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)