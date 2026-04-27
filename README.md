# AI Interview Simulator

AI Interview Simulator is a full-stack web app that lets users practice mock interviews with AI-generated technical and HR questions, submit text answers, receive instant feedback, and review a final score with improvement tips.

It is designed as a practical interview-prep tool and a clean demo project for showcasing FastAPI, AI-assisted evaluation, and a responsive frontend workflow.

## Features

- AI-generated interview questions
- Mixed technical and HR / behavioral interview flow
- Session-based interview experience
- Text answer submission
- Per-question AI evaluation
- Final score, verdict, strengths, and improvement tips
- Session expiry cleanup
- Input validation and safer CORS configuration
- Responsive frontend UI
- Legacy compatibility endpoints for the original prototype flow

## Demo Flow

1. Enter a role and select the number of questions.
2. Start the interview.
3. Answer questions one by one.
4. Review instant AI feedback after each response.
5. Finish the interview and view the final report.

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: FastAPI
- Validation: Pydantic
- AI / NLP: Hugging Face Transformers
- Language: Python

## Project Structure

```text
AI Interview Simulator/
├── backend/
│   ├── main.py
│   ├── interview.py
│   └── evaluator.py
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── requirements.txt
└── LICENSE
```

## How It Works

### Backend

- `backend/main.py` manages API routes, interview sessions, expiration, and final report delivery.
- `backend/interview.py` generates a balanced mix of technical and HR questions with fallback question banks.
- `backend/evaluator.py` scores answers, generates feedback, and summarizes the full session.

### Frontend

- `frontend/index.html` renders the interview interface.
- `frontend/script.js` handles API calls and updates the UI.
- `frontend/style.css` provides the visual layout and responsive design.

## API Endpoints

### Core session endpoints

- `POST /start`
  - Starts a new interview session.
  - Body:
    ```json
    {
      "role": "Software Engineer",
      "total_questions": 6
    }
    ```

- `POST /answer`
  - Submits a text answer for the current question.
  - Body:
    ```json
    {
      "session_id": "your-session-id",
      "answer": "Your response here"
    }
    ```

- `GET /result/{session_id}`
  - Returns the final report after the interview is completed.

### Legacy compatibility endpoints

- `GET /question`
- `POST /evaluate`

### Health check

- `GET /`

## Setup

### 1. Clone or open the project

Open the project folder in VS Code or your terminal.

### 2. Create and activate a virtual environment

On Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Start the backend

Run this from the backend folder:

```powershell
cd backend
uvicorn main:app --reload
```

The API will usually be available at `http://127.0.0.1:8000`.

### 5. Open the frontend

Open `frontend/index.html` in your browser, or use a local static server / Live Server extension.

## Environment Variables

You can configure the backend with these optional environment variables:

- `ALLOWED_ORIGINS`
  - Comma-separated list of allowed frontend origins.
  - Example:
    ```powershell
    $env:ALLOWED_ORIGINS="http://localhost:5173,http://127.0.0.1:5500"
    ```

- `SESSION_TTL_MINUTES`
  - Session expiration time in minutes.
  - Default: `45`

## Notes About The AI Model

- The app uses Hugging Face Transformers for both question generation and answer evaluation.
- On first run, the model may take time to download.
- If model generation fails, the app falls back to built-in question banks and heuristic scoring so the experience still works.


## Future Improvements

- Voice-based answers using speech-to-text
- Persistent session storage with a database
- Better role-specific scoring rubrics
- Progress tracking across multiple interviews
- Support for more advanced model providers

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

## Author

Created by Hagar.