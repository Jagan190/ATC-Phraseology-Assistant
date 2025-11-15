# ATC Phraseology Assistant

A Flask-based web application designed to assist with Air Traffic Control (ATC) phraseology. It provides tools for generating standardized ATC phrases and practicing phraseology through interactive prompts with similarity scoring.

## Features

- **Phrase Generation**: Select from predefined ATC phrase templates and fill in dynamic fields to generate standardized communications.
- **Audio Support**: Optional text-to-speech audio generation for phrases using Google Text-to-Speech (gTTS).
- **Practice Mode**: Interactive practice with random prompts, user input comparison, and similarity scoring against expected phrases.
- **Web Interface**: Clean, responsive UI built with Bootstrap.
- **Integration Tests**: Included test script to verify functionality against a running instance.

## Supported Phrase Templates

- Clearance to Land
- Taxi for Departure
- Takeoff Clearance
- Frequency Change
- Position Reporting
- Altitude Clearance
- Hold Clearance

## Installation

1. Clone or download the project files.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. (Optional) For audio features, ensure gTTS is installed (included in requirements).

## Usage

1. Start the Flask application:
   ```bash
   python app.py
   ```
   The app will run on `http://localhost:7860`.

2. Open your browser and navigate to the URL.

3. **Phrase Generation**:
   - Select a template from the dropdown.
   - Fill in optional fields as needed.
   - Click "Generate" to create the phrase.
   - Listen to the audio if available.

4. **Practice Mode**:
   - Click "Practice Mode" from the home page.
   - A random prompt will be displayed.
   - Type your response in the text area.
   - Submit to see similarity score and expected phrase.

## Running Tests

The project includes integration tests to verify functionality:

1. Start the Flask app as described above.
2. In a separate terminal, run:
   ```bash
   python run_tests.py
   ```
   This will test various endpoints, generate sample phrases, and run practice cycles. Outputs are saved to `./test_output/`.

## Project Structure

```
.
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── run_tests.py          # Integration test script
├── README.md             # This file
├── static/               # Static files (audio files)
├── templates/            # Jinja2 HTML templates
│   ├── index.html        # Home page template
│   └── practice.html     # Practice mode template
└── test_output/          # Test output directory (created by tests)
```

## Dependencies

- Flask==2.3.2: Web framework
- requests==2.31.0: HTTP library for tests
- gTTS==2.4.0: Google Text-to-Speech (optional, for audio features)

## Requirements

- Python 3.6+
- Internet connection (for gTTS audio generation)

## License

This project is open-source. Please check individual dependencies for their respective licenses.
