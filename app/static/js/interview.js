document.addEventListener('DOMContentLoaded', function() {
    const startModal = new bootstrap.Modal(document.getElementById('startModal'));
    startModal.show();

    document.getElementById('confirm-start-btn').addEventListener('click', function() {
        startModal.hide();
        startCamera();
        // Initialize AI components
        if (typeof cocoSsd !== 'undefined') {
            loadModel();
        } else {
            console.warn("COCO-SSD not loaded");
        }
    });

    const video = document.getElementById('videoElement');
    const startBtn = document.getElementById('start-btn');
    const stopBtn = document.getElementById('stop-btn');
    const transcriptionText = document.getElementById('transcription-text');
    let recognition;
    let isRecording = false;

    // Camera Logic
    function startCamera() {
        if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
            navigator.mediaDevices.getUserMedia({ video: true })
                .then(function(stream) {
                    video.srcObject = stream;
                    video.play();
                    // Start detection loop once video plays
                    video.onloadeddata = () => {
                        predictWebcam();
                    };
                })
                .catch(function(err) {
                    console.error("Camera error:", err);
                    alert("Camera access denied or not available.");
                });
        }
    }

    // Speech Recognition Logic
    if ('webkitSpeechRecognition' in window) {
        recognition = new webkitSpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;

        recognition.onstart = function() {
            isRecording = true;
            startBtn.disabled = true;
            stopBtn.disabled = false;
            startBtn.textContent = "Listening...";
        };

        recognition.onresult = function(event) {
            let interim_transcript = '';
            let final_transcript = '';

            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    final_transcript += event.results[i][0].transcript;
                } else {
                    interim_transcript += event.results[i][0].transcript;
                }
            }
            transcriptionText.innerHTML = final_transcript + '<span style="color: #999">' + interim_transcript + '</span>';
        };

        recognition.onerror = function(event) {
            console.error("Speech error:", event.error);
        };

        recognition.onend = function() {
            isRecording = false;
            startBtn.disabled = false;
            stopBtn.disabled = true;
            startBtn.textContent = "Start Answer (mic)";

            // Auto submit answer when stopped (if there is text)
            const text = transcriptionText.innerText;
            if (text && text !== "Waiting for speech..." && text.trim().length > 0) {
                submitAnswer(text);
            }
        };
    } else {
        transcriptionText.textContent = "Web Speech API not supported in this browser.";
    }

    startBtn.addEventListener('click', () => {
        transcriptionText.textContent = "";
        recognition.start();
    });

    stopBtn.addEventListener('click', () => {
        recognition.stop();
    });

    function submitAnswer(text) {
        fetch('/api/submit_answer', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ answer: text }),
        })
        .then(response => response.json())
        .then(data => {
            document.getElementById('score-display').textContent = data.score;
            document.getElementById('feedback-display').textContent = data.feedback;
        })
        .catch((error) => {
            console.error('Error:', error);
        });
    }

    // AI Object Detection Logic
    let model = undefined;

    async function loadModel() {
        document.getElementById('ai-status').textContent = "AI Status: Loading Model...";
        model = await cocoSsd.load();
        document.getElementById('ai-status').textContent = "AI Status: Active";
    }

    function predictWebcam() {
        if (!model || !video) {
            window.requestAnimationFrame(predictWebcam);
            return;
        }

        model.detect(video).then(predictions => {
            // Count people and devices
            let personCount = 0;
            let deviceCount = 0;

            predictions.forEach(prediction => {
                if (prediction.class === 'person') {
                    personCount++;
                }
                if (['cell phone', 'laptop', 'remote'].includes(prediction.class)) {
                    deviceCount++;
                }
            });

            // Update UI
            document.getElementById('person-count').textContent = personCount;
            document.getElementById('device-count').textContent = deviceCount;

            const aiStatus = document.getElementById('ai-status');

            // Basic alerts
            if (personCount > 1) {
                aiStatus.textContent = "WARNING: Multiple people detected!";
                aiStatus.classList.remove('bg-dark');
                aiStatus.classList.add('bg-danger');
            } else if (deviceCount > 0) {
                aiStatus.textContent = "WARNING: Electronic device detected!";
                 aiStatus.classList.remove('bg-dark');
                aiStatus.classList.add('bg-danger');
            } else {
                aiStatus.textContent = "AI Status: Monitoring Safe";
                aiStatus.classList.remove('bg-danger');
                aiStatus.classList.add('bg-dark');
            }

            // Loop
            window.requestAnimationFrame(predictWebcam);
        });
    }
});
