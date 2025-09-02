# 🧠 AI Study Buddy - Flashcard Generator

Transform your study notes into interactive flashcards with AI! This application combines frontend HTML/CSS/JS with a Python Flask backend and MySQL database to create an intelligent study companion.

## ✨ Features

- **AI-Powered Question Generation**: Uses Hugging Face API to generate relevant quiz questions from your study notes
- **Interactive Flashcards**: Beautiful, animated flashcard interface with flip effects
- **Save & Organize**: Store your flashcard sets in a MySQL database for future use
- **Responsive Design**: Works perfectly on desktop and mobile devices
- **Real-time Generation**: Get instant flashcards from any text input

## 🛠️ Tech Stack

- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Backend**: Python Flask
- **Database**: MySQL
- **AI Integration**: Hugging Face Question-Answering API
- **Styling**: Modern CSS with animations and responsive design

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- MySQL 5.7+
- Git

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd study-buddy
   ```

2. **Set up Python environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Set up MySQL database**
   ```bash
   mysql -u root -p
   source database_setup.sql
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials and API keys
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Open your browser**
   Navigate to `http://localhost:5000`

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# Database Configuration
DB_HOST=localhost
DB_USER=your_mysql_user
DB_PASSWORD=your_mysql_password
DB_NAME=study_buddy

# Hugging Face API
HUGGING_FACE_API_KEY=your_hugging_face_api_key

# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your_secret_key_here
```

### Hugging Face API Setup

1. Go to [Hugging Face](https://huggingface.co/)
2. Create an account and get your API token
3. Add the token to your `.env` file

## 📁 Project Structure

```
study-buddy/
├── app.py                 # Flask backend application
├── ai_integration.py      # AI question generation module
├── database_setup.sql     # MySQL database schema
├── index.html            # Main HTML file
├── styles.css            # CSS styling and animations
├── script.js             # Frontend JavaScript
├── requirements.txt      # Python dependencies
├── README.md            # This file
└── templates/           # Flask templates (auto-created)
```

## 🎯 How It Works

1. **Input**: User pastes study notes into the textarea
2. **AI Processing**: Python backend sends text to Hugging Face API
3. **Question Generation**: AI generates 5 relevant quiz questions
4. **Display**: JavaScript creates interactive flashcards
5. **Storage**: Flashcards can be saved to MySQL database
6. **Review**: Users can flip cards, navigate, and study

## 🔌 API Endpoints

- `POST /api/generate-flashcards` - Generate flashcards from study notes
- `POST /api/save-flashcards` - Save a flashcard set
- `GET /api/get-flashcards` - Retrieve all saved flashcard sets
- `GET /api/get-flashcard-set/<id>` - Get specific flashcard set
- `DELETE /api/delete-flashcard-set/<id>` - Delete flashcard set

## 🎨 Frontend Features

- **Modern UI**: Clean, professional design with gradient backgrounds
- **Smooth Animations**: CSS transitions and hover effects
- **Responsive Layout**: Works on all screen sizes
- **Interactive Cards**: Click to flip, keyboard navigation
- **Local Storage**: Temporary storage for current session
- **Modal Views**: Full-screen card viewing

## 🗄️ Database Schema

The application uses MySQL with the following main tables:

- `users` - User accounts (for future expansion)
- `flashcard_sets` - Collections of flashcards
- `flashcards` - Individual question/answer pairs
- `study_sessions` - Track study progress
- `card_performance` - Performance analytics

## 🧪 Testing

Run the test suite:

```bash
pytest tests/
```

## 🚀 Deployment

### Production Setup

1. **Use a production WSGI server**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

2. **Set up a reverse proxy** (nginx recommended)

3. **Configure SSL** for HTTPS

4. **Set production environment variables**

### Docker Deployment

```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Hugging Face](https://huggingface.co/) for AI model APIs
- [Flask](https://flask.palletsprojects.com/) for the web framework
- [Font Awesome](https://fontawesome.com/) for icons
- [Google Fonts](https://fonts.google.com/) for typography

## 🐛 Troubleshooting

### Common Issues

1. **Database Connection Error**
   - Check MySQL is running
   - Verify database credentials in `.env`
   - Ensure database exists

2. **API Key Issues**
   - Verify Hugging Face API key is correct
   - Check API quota limits
   - Ensure internet connectivity

3. **Frontend Not Loading**
   - Check Flask is running on port 5000
   - Verify CORS is enabled
   - Check browser console for errors

### Getting Help

- Check the [Issues](https://github.com/your-repo/issues) page
- Create a new issue with detailed error information
- Include your environment details (OS, Python version, etc.)

## 🔮 Future Enhancements

- [ ] User authentication and accounts
- [ ] Spaced repetition algorithm
- [ ] Study progress tracking
- [ ] Multiple AI model support
- [ ] Export flashcards to PDF
- [ ] Collaborative study groups
- [ ] Mobile app version
- [ ] Advanced analytics dashboard

---

**Happy Studying! 📚✨**


