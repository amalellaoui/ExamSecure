// Configuration initiale
const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
let examTime = 0;
const clock = document.getElementById('timer');
const timeMax = 10; // Changé de 20 à 10 minutes
let timerInterval;
let examReportId = sessionStorage.getItem('examReportId') || null;
let isSubmitting = false;

// Variables pour l'examen
let currentQuiz = parseInt(sessionStorage.getItem('currentQuiz')) || 0;
let score = parseInt(sessionStorage.getItem('score')) || 0;
let quizData = [];

// Variables de détection (renommées pour éviter les conflits)
let multiFacesExamCount = 0;
let anotherFaceExamCount = 0;
let noFaceExamCount = 0;
let lookingAwayExamCount = 0;
let speakingExamCount = 0;
let deviceExamCount = 0;

// Démarrer le rapport d'examen
async function startExamReport() {
    if (examReportId) return examReportId;

    try {
        const response = await fetch('/start_exam_report/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': csrftoken
            },
            body: `exam_id=${idExam}&student_id=${idStudent}`
        });

        if (!response.ok) throw new Error("Échec de la requête réseau");
        
        const data = await response.json();
        if (!data.success) throw new Error(data.error || "Échec de la création du rapport");

        examReportId = data.report_id;
        sessionStorage.setItem('examReportId', examReportId);
        console.log("Rapport d'examen démarré avec ID:", examReportId);
        return examReportId;
    } catch (error) {
        console.error("Erreur lors du démarrage du rapport:", error);
        throw error;
    }
}

// Gestion du timer
function startTimer() {
    examTime = parseInt(sessionStorage.getItem('examTime')) || 0;
    
    const minutes = Math.floor((timeMax * 60 - examTime) / 60);
    const seconds = (timeMax * 60 - examTime) % 60;
    if (clock) clock.textContent = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;

    examTime++;
    sessionStorage.setItem('examTime', examTime);

    if (examTime >= timeMax * 60) {
        clearInterval(timerInterval);
        finishExam();
    }
}

// Initialiser le quiz
function initQuiz(data) {
    const quizEl = document.getElementById('quiz');
    const spinner = document.querySelector('.spinner-border');
    
    if (!quizEl || !spinner) {
        console.error("Éléments du quiz introuvables dans le DOM");
        return;
    }
    
    quizEl.classList.remove('d-none');
    spinner.classList.add('d-none');
    if (clock) clock.classList.remove('d-none');
    
    quizData = data;
    sessionStorage.setItem('examData', JSON.stringify(data));
    sessionStorage.setItem('examActive', 'true');
    
    if (!timerInterval) {
        timerInterval = setInterval(startTimer, 1000);
    }

    loadQuestion();
}

// Charger une question
function loadQuestion() {
    const currentQuestion = quizData[currentQuiz];
    if (!currentQuestion) return;

    const questionEl = document.getElementById('question');
    const aText = document.getElementById('a_text');
    const bText = document.getElementById('b_text');
    const cText = document.getElementById('c_text');
    const dText = document.getElementById('d_text');
    const submitBtn = document.getElementById('submit');

    if (!questionEl || !aText || !bText || !cText || !dText || !submitBtn) {
        console.error("Éléments de question introuvables");
        return;
    }

    questionEl.textContent = currentQuestion.question;
    aText.textContent = currentQuestion.a;
    bText.textContent = currentQuestion.b;
    cText.textContent = currentQuestion.c;
    dText.textContent = currentQuestion.d;
    questionEl.dataset.questionId = currentQuestion.id;

    // Désélectionner toutes les réponses
    document.querySelectorAll('.answer').forEach(el => el.checked = false);

    // Configurer le bouton submit
    submitBtn.onclick = submitAnswer;

    // Déclencher l'événement de changement de question
    const questionChangedEvent = new Event('questionChanged');
    document.dispatchEvent(questionChangedEvent);
}

// Soumettre une réponse
function submitAnswer() {
    const selected = document.querySelector('input[name="answer"]:checked');
    if (!selected) {
        alert('Veuillez sélectionner une réponse');
        return;
    }

    const questionId = document.getElementById('question').dataset.questionId;
    if (!questionId) {
        console.error("ID de question introuvable");
        return;
    }

    // Stocker la réponse
    sessionStorage.setItem(`answer_${questionId}`, selected.id);

    // Mettre à jour le score si correct
    if (selected.id === quizData[currentQuiz].correct) {
        score++;
        sessionStorage.setItem('score', score);
    }

    // Passer à la question suivante
    currentQuiz++;
    sessionStorage.setItem('currentQuiz', currentQuiz);

    if (currentQuiz < quizData.length) {
        loadQuestion();
    } else {
        sessionStorage.setItem('examFinished', 'true');
        finishExam();
    }
}

// Charger les questions de l'examen
async function loadExamQuestions() {
    try {
        // Vérifier d'abord le cache session
        const cachedData = sessionStorage.getItem('examData');
        if (cachedData) {
            initQuiz(JSON.parse(cachedData));
            return;
        }

        const response = await fetch(`/get-exam/${idExam}?_=${Date.now()}`, {
            headers: {
                'Cache-Control': 'no-cache'
            }
        });

        if (!response.ok) throw new Error("Échec du chargement de l'examen");
        
        const data = await response.json();
        if (!data?.data) throw new Error("Données d'examen invalides");

        initQuiz(data.data);
    } catch (error) {
        console.error("Erreur lors du chargement des questions:", error);
        alert("Erreur de chargement. Veuillez rafraîchir la page.");
    }
}

// Terminer l'examen
async function finishExam() {
    try {
        const quizResult = await submitQuiz();
        console.log("Quiz submitted, result:", quizResult);
        
        // Envoyer le rapport d'examen et attendre sa complétion
        await sendExamReport();
        console.log("Exam report successfully sent");
        
        // Nettoyage du sessionStorage
        ['score', 'examTime', 'currentQuiz', 'examFinished', 'examData', 'examReportId'].forEach(key => {
            sessionStorage.removeItem(key);
        });
        
        // Redirection vers la page des résultats
        window.location.href = `/exam_results/${idExam}/`;
        
    } catch (error) {
        console.error("Erreur lors de la fin de l'examen:", error);
        alert("Une erreur est survenue. Veuillez contacter l'administrateur.");
    }
}

// Soumettre les réponses du quiz
async function submitQuiz() {
    if (isSubmitting) return;
    isSubmitting = true;

    try {
        const formData = new FormData();
        formData.append('csrfmiddlewaretoken', csrftoken);
        formData.append('idStudent', idStudent);
        formData.append('idExam', idExam);

        // Envoyer les réponses dans les deux formats pour compatibilité
        quizData.forEach(quiz => {
            const answer = sessionStorage.getItem(`answer_${quiz.id}`);
            if (answer) {
                formData.append(`answer_${quiz.id}`, answer);  // Format attendu par la vue
                formData.append(`answers[${quiz.id}]`, answer); // Format alternatif
            }
        });

        const response = await fetch('/creerNote/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': csrftoken
            },
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => null);
            throw new Error(errorData?.error || "Échec de l'envoi des réponses");
        }
        
        return await response.json();
    } catch (error) {
        console.error("Erreur détaillée:", {
            message: error.message,
            stack: error.stack,
            dataSent: {
                idExam,
                idStudent,
                answers: quizData.map(q => ({
                    id: q.id,
                    answer: sessionStorage.getItem(`answer_${q.id}`)
                }))
            }
        });
        throw error;
    } finally {
        isSubmitting = false;
    }
}

// Envoyer le rapport d'examen final
async function sendExamReport() {
    if (!examReportId || isSubmitting) return;

    isSubmitting = true;
    try {
        const counts = {
            multiFaces: multiFacesExamCount,
            detectAnotherFace: anotherFaceExamCount,
            noFace: noFaceExamCount,
            lookingAwayCount: lookingAwayExamCount,
            audioSuspicionLevel: speakingExamCount,
            electronicDeviceCount: deviceExamCount,
            bookCount: 0
        };

        const response = await fetch('/end_exam_report/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': csrftoken
            },
            body: `report_id=${examReportId}&counts=${encodeURIComponent(JSON.stringify(counts))}`
        });

        if (!response.ok) throw new Error("Échec de l'envoi du rapport");
        
        return await response.json();
    } catch (error) {
        console.error("Erreur lors de l'envoi du rapport:", error);
        throw error;
    } finally {
        isSubmitting = false;
    }
}

// Démarrer l'examen
async function startExam() {
    try {
        await startExamReport();
        await loadExamQuestions();
    } catch (error) {
        console.error("Erreur d'initialisation:", error);
        await loadExamQuestions(); // Essayer de charger les questions même si le rapport échoue
    }
}

// Initialisation
document.addEventListener('DOMContentLoaded', () => {
    if (typeof idExam !== 'undefined' && typeof idStudent !== 'undefined') {
        startExam();
    } else {
        console.error("Variables idExam ou idStudent non définies");
    }
});

// Gestion de la fermeture de la page
window.addEventListener('beforeunload', async (event) => {
    if (sessionStorage.getItem('examFinished') || isSubmitting) return;
    
    if (isSubmitting) {
        event.preventDefault();
        event.returnValue = "Vos réponses sont en cours d'envoi. Veuillez patienter.";
        return;
    }

    try {
        await sendExamReport();
        sessionStorage.setItem('examFinished', 'true');
    } catch (error) {
        console.error("Erreur lors de l'envoi du rapport avant fermeture:", error);
    }
});