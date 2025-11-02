# 🌍 Wanderlust - Travel Community Platform

A decentralized travel community platform built with Streamlit, Firebase, and Web3. Connect with travelers worldwide, join groups, and make crypto payments!

## ✨ Features

- 🔐 **User Authentication** - Secure Firebase authentication
- 👥 **Travel Groups** - Create and join travel groups
- 💬 **Real-time Chat** - Group messaging with Firebase
- 📹 **Video/Audio Calls** - Free Jitsi Meet integration
- 💳 **Crypto Payments** - Web3 integration with Ganache
- 🪙 **Token System** - Purchase tokens to join groups

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Ganache (for blockchain testing)
- Firebase Account

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/YOUR_USERNAME/wanderlust.git
cd wanderlust
```

2. **Create virtual environment**
```bash
python -m venv venv

# Activate on Windows
venv\Scripts\activate

# Activate on Mac/Linux
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Setup Firebase**
- Create a Firebase project at [Firebase Console](https://console.firebase.google.com/)
- Download `firebase-credentials.json` and place it in the project root
- Or configure Streamlit secrets (see Configuration section)

5. **Setup Ganache**
- Download and install [Ganache](https://trufflesuite.com/ganache/)
- Start Ganache on port 7545
- Update `VENDOR_WALLET_ADDRESS` in `wanderlust_app.py` with Account 0 from Ganache

### Configuration

#### Option 1: Local Firebase Credentials
Place your `firebase-credentials.json` in the project root.

#### Option 2: Streamlit Secrets (Recommended for deployment)
Create `.streamlit/secrets.toml`:
```toml
[firebase]
type = "service_account"
project_id = "your-project-id"
private_key_id = "your-private-key-id"
private_key = "your-private-key"
client_email = "your-client-email"
client_id = "your-client-id"
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.googleapis.com/token"
auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
client_x509_cert_url = "your-cert-url"
```

### Running the App

```bash
streamlit run wanderlust_app.py
```

The app will open at `http://localhost:8501`

## 🔧 Tech Stack

- **Frontend:** Streamlit
- **Backend:** Firebase (Firestore, Authentication)
- **Blockchain:** Web3.py, Ganache
- **Video Calls:** Jitsi Meet
- **Language:** Python 3.8+

## 📁 Project Structure

```
wanderlust/
├── wanderlust_app.py       # Main application file
├── requirements.txt        # Python dependencies
├── .gitignore             # Git ignore file
├── README.md              # This file
├── firebase-credentials.json  # Firebase config (not in git)
└── venv/                  # Virtual environment (not in git)
```

## 🎮 Usage

1. **Sign Up** - Create an account with email and password
2. **Buy Tokens** - Purchase tokens using crypto (via Ganache)
3. **Browse Groups** - Explore travel groups
4. **Join Groups** - Use tokens to join groups
5. **Chat & Call** - Communicate with group members

## 🔒 Security Notes

- Never commit `firebase-credentials.json` to GitHub
- Private keys are used only for transactions and never stored
- Use environment variables for production deployment

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License.

## 👨‍💻 Author

ThameemKing



⭐ **Star this repo if you find it helpful!**