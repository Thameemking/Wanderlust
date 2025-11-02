# Wanderlust - Travel Community Platform
# Complete App with Jitsi Video Calls + Web3 Crypto Payments
# File: wanderlust_app.py

import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
import datetime
from typing import Dict, List, Optional
import time
import hashlib
import json

# Web3 imports for crypto payments
try:
    from web3 import Web3
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False
    st.warning("⚠️ Web3.py not installed. Run: pip install web3")

# ===========================
# WEB3 / GANACHE CONFIGURATION
# ===========================

class Web3Payment:
    """Handle crypto payments via Ganache"""
    
    # CONFIGURATION - Update with YOUR Ganache setup
    GANACHE_URL = "http://127.0.0.1:7545"  # Default Ganache RPC URL
    
    # ⭐ VENDOR WALLET - Where ALL payments are collected (Use Account 0 from Ganache)
    VENDOR_WALLET_ADDRESS = "0xEA63714aDecf4e93a91E165bA115CFA1917E87AA"  # Replace with YOUR vendor wallet
    
    # Token prices in ETH
    TOKEN_PACKAGES = {
        "Starter": {"tokens": 50, "eth": 0.01},
        "Popular": {"tokens": 150, "eth": 0.025},
        "Premium": {"tokens": 500, "eth": 0.05}
    }
    
    def __init__(self):
        if WEB3_AVAILABLE:
            self.w3 = Web3(Web3.HTTPProvider(self.GANACHE_URL))
            self.is_connected = self.w3.is_connected()
        else:
            self.is_connected = False
    
    def get_balance(self, address: str) -> float:
        """Get ETH balance of an address"""
        try:
            if not self.is_connected:
                return 0.0
            balance_wei = self.w3.eth.get_balance(address)
            balance_eth = self.w3.from_wei(balance_wei, 'ether')
            return float(balance_eth)
        except Exception as e:
            st.error(f"Error getting balance: {str(e)}")
            return 0.0
    
    def send_payment(self, from_address: str, private_key: str, amount_eth: float) -> Optional[str]:
        """Send ETH payment from user to vendor wallet"""
        try:
            if not self.is_connected:
                st.error("❌ Not connected to Ganache!")
                return None
            
            # Validate addresses
            if not self.w3.is_address(from_address):
                st.error("❌ Invalid sender address!")
                return None
            
            if not self.w3.is_address(self.VENDOR_WALLET_ADDRESS):
                st.error("❌ Invalid vendor wallet address! Please configure VENDOR_WALLET_ADDRESS.")
                return None
            
            # Check sender balance
            balance = self.get_balance(from_address)
            if balance < amount_eth:
                st.error(f"❌ Insufficient balance! You have {balance:.4f} ETH, need {amount_eth:.4f} ETH")
                return None
            
            # Get nonce
            nonce = self.w3.eth.get_transaction_count(from_address)
            
            # Build transaction
            tx = {
                'nonce': nonce,
                'to': self.w3.to_checksum_address(self.VENDOR_WALLET_ADDRESS),
                'value': self.w3.to_wei(amount_eth, 'ether'),
                'gas': 21000,
                'gasPrice': self.w3.eth.gas_price,
                'chainId': 1337  # Ganache default chain ID
            }
            
            # Sign transaction
            signed_tx = self.w3.eth.account.sign_transaction(tx, private_key)
            
            # Send transaction - handle both old and new Web3.py versions
            try:
                raw_transaction = signed_tx.raw_transaction
            except AttributeError:
                raw_transaction = signed_tx.rawTransaction
            
            tx_hash = self.w3.eth.send_raw_transaction(raw_transaction)
            
            # Wait for receipt (with timeout)
            tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
            
            if tx_receipt['status'] == 1:
                return tx_hash.hex()
            else:
                st.error("❌ Transaction failed on blockchain!")
                return None
            
        except ValueError as e:
            if "insufficient funds" in str(e).lower():
                st.error("❌ Insufficient funds for gas + transfer!")
            else:
                st.error(f"❌ Transaction error: {str(e)}")
            return None
        except Exception as e:
            st.error(f"❌ Payment failed: {str(e)}")
            return None
    
    def verify_transaction(self, tx_hash: str) -> Optional[Dict]:
        """Verify a transaction"""
        try:
            if not self.is_connected:
                return None
            
            tx = self.w3.eth.get_transaction(tx_hash)
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            return {
                'hash': tx_hash,
                'from': tx['from'],
                'to': tx['to'],
                'value': self.w3.from_wei(tx['value'], 'ether'),
                'status': 'success' if tx_receipt['status'] == 1 else 'failed',
                'block': tx_receipt['blockNumber']
            }
        except Exception as e:
            st.error(f"Error verifying transaction: {str(e)}")
            return None

# Initialize Web3
web3_payment = Web3Payment() if WEB3_AVAILABLE else None

# ===========================
# JITSI MEET VIDEO CALL CONFIG (FREE)
# ===========================

class JitsiCall:
    """Handle video/audio calls using Jitsi Meet (Free, no API key needed)"""
    
    @staticmethod
    def generate_room_name(group_id: str) -> str:
        """Generate unique room name for a group"""
        return f"wanderlust-{group_id}"
    
    @staticmethod
    def render_video_call(group_id: str, group_name: str, user_name: str, call_type: str = 'video'):
        """Render Jitsi Meet video/audio call interface"""
        room_name = JitsiCall.generate_room_name(group_id)
        
        # Configure Jitsi settings based on call type
        video_muted = 'true' if call_type == 'audio' else 'false'
        
        jitsi_html = f"""
        <div id="jitsi-container" style="height: 600px; width: 100%;"></div>
        
        <script src='https://meet.jit.si/external_api.js'></script>
        <script>
            const domain = 'meet.jit.si';
            const options = {{
                roomName: '{room_name}',
                width: '100%',
                height: 600,
                parentNode: document.querySelector('#jitsi-container'),
                userInfo: {{
                    displayName: '{user_name}'
                }},
                configOverwrite: {{
                    startWithAudioMuted: false,
                    startWithVideoMuted: {video_muted},
                    enableWelcomePage: false,
                    prejoinPageEnabled: false,
                    disableDeepLinking: true
                }},
                interfaceConfigOverwrite: {{
                    TOOLBAR_BUTTONS: [
                        'microphone', 'camera', 'closedcaptions', 'desktop',
                        'fullscreen', 'fodeviceselection', 'hangup', 'profile',
                        'chat', 'settings', 'raisehand', 'videoquality',
                        'filmstrip', 'stats', 'shortcuts', 'tileview'
                    ],
                    SHOW_JITSI_WATERMARK: false,
                    SHOW_WATERMARK_FOR_GUESTS: false,
                    DEFAULT_REMOTE_DISPLAY_NAME: 'Traveler'
                }}
            }};
            
            const api = new JitsiMeetExternalAPI(domain, options);
            
            // Set initial video state for audio-only calls
            if ({video_muted}) {{
                api.executeCommand('toggleVideo');
            }}
        </script>
        """
        
        st.components.v1.html(jitsi_html, height=650)

# ===========================
# FIREBASE INITIALIZATION
# ===========================

@st.cache_resource
def initialize_firebase():
    """Initialize Firebase Admin SDK"""
    if not firebase_admin._apps:
        try:
            cred = credentials.Certificate("firebase-credentials.json")
            firebase_admin.initialize_app(cred)
        except FileNotFoundError:
            try:
                firebase_config = dict(st.secrets["firebase"])
                cred = credentials.Certificate(firebase_config)
                firebase_admin.initialize_app(cred)
            except Exception as e:
                st.error("⚠️ Firebase credentials not found!")
                st.stop()
    return firestore.client()

try:
    db = initialize_firebase()
except Exception as e:
    st.error(f"Failed to initialize Firebase: {str(e)}")
    st.stop()

# ===========================
# SESSION STATE
# ===========================

def init_session_state():
    defaults = {
        'user_id': None,
        'user_email': None,
        'user_name': None,
        'tokens': 50,
        'view': 'auth',
        'selected_group_id': None,
        'in_call': False,
        'call_type': None,
        'user_wallet_address': None
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_session_state()

# ===========================
# FIREBASE DATABASE FUNCTIONS
# ===========================

class FirebaseDB:
    
    @staticmethod
    def create_user(email: str, password: str, name: str, wallet_address: str = None) -> Optional[str]:
        try:
            from firebase_admin import auth as firebase_auth
            user = firebase_auth.create_user(
                email=email,
                password=password,
                display_name=name
            )
            
            db.collection('users').document(user.uid).set({
                'name': name,
                'email': email,
                'tokens': 50,
                'wallet_address': wallet_address,
                'created_at': firestore.SERVER_TIMESTAMP,
                'joined_groups': [],
                'created_groups': []
            })
            
            return user.uid
        except Exception as e:
            st.error(f"Error creating user: {str(e)}")
            return None
    
    @staticmethod
    def get_user_by_email(email: str) -> Optional[Dict]:
        try:
            users = db.collection('users').where('email', '==', email).limit(1).get()
            if users:
                user_doc = users[0]
                user_data = user_doc.to_dict()
                user_data['uid'] = user_doc.id
                return user_data
            return None
        except Exception as e:
            st.error(f"Error fetching user: {str(e)}")
            return None
    
    @staticmethod
    def get_user_data(uid: str) -> Optional[Dict]:
        try:
            doc = db.collection('users').document(uid).get()
            if doc.exists:
                return doc.to_dict()
            return None
        except Exception as e:
            return None
    
    @staticmethod
    def update_user_tokens(uid: str, new_token_count: int):
        try:
            db.collection('users').document(uid).update({'tokens': new_token_count})
            st.session_state.tokens = new_token_count
        except Exception as e:
            st.error(f"Error updating tokens: {str(e)}")
    
    @staticmethod
    def create_group(uid: str, group_data: Dict) -> Optional[str]:
        try:
            group_info = {
                'name': group_data['name'],
                'description': group_data['description'],
                'city': group_data['city'],
                'travel_date': group_data['travel_date'],
                'join_cost': group_data['join_cost'],
                'creator_id': uid,
                'creator_name': st.session_state.user_name,
                'members': [uid],
                'member_count': 1,
                'status': 'active',
                'created_at': firestore.SERVER_TIMESTAMP
            }
            
            doc_ref = db.collection('groups').add(group_info)
            group_id = doc_ref[1].id
            
            db.collection('users').document(uid).update({
                'created_groups': firestore.ArrayUnion([group_id]),
                'joined_groups': firestore.ArrayUnion([group_id])
            })
            
            return group_id
        except Exception as e:
            st.error(f"Error creating group: {str(e)}")
            return None
    
    @staticmethod
    def get_all_groups() -> List[Dict]:
        try:
            groups = []
            docs = db.collection('groups').where('status', '==', 'active').stream()
            for doc in docs:
                group = doc.to_dict()
                group['id'] = doc.id
                groups.append(group)
            return groups
        except Exception as e:
            return []
    
    @staticmethod
    def get_user_groups(uid: str) -> List[Dict]:
        try:
            groups = []
            docs = db.collection('groups').where('members', 'array_contains', uid).stream()
            for doc in docs:
                group = doc.to_dict()
                group['id'] = doc.id
                groups.append(group)
            return groups
        except Exception as e:
            return []
    
    @staticmethod
    def join_group(group_id: str, uid: str, user_name: str) -> bool:
        try:
            db.collection('groups').document(group_id).update({
                'members': firestore.ArrayUnion([uid]),
                'member_count': firestore.Increment(1)
            })
            
            db.collection('users').document(uid).update({
                'joined_groups': firestore.ArrayUnion([group_id])
            })
            
            FirebaseDB.send_message(group_id, 'system', 'System', f"🎉 {user_name} joined the group!")
            return True
        except Exception as e:
            st.error(f"Error joining group: {str(e)}")
            return False
    
    @staticmethod
    def send_message(group_id: str, sender_id: str, sender_name: str, message: str):
        try:
            db.collection('groups').document(group_id).collection('messages').add({
                'sender_id': sender_id,
                'sender_name': sender_name,
                'message': message,
                'timestamp': firestore.SERVER_TIMESTAMP
            })
        except Exception as e:
            st.error(f"Error sending message: {str(e)}")
    
    @staticmethod
    def get_messages(group_id: str, limit: int = 100) -> List[Dict]:
        try:
            messages = []
            docs = db.collection('groups').document(group_id).collection('messages')\
                .order_by('timestamp', direction=firestore.Query.ASCENDING)\
                .limit(limit).stream()
            
            for doc in docs:
                msg = doc.to_dict()
                messages.append(msg)
            
            return messages
        except Exception as e:
            return []
    
    @staticmethod
    def get_group_details(group_id: str) -> Optional[Dict]:
        try:
            doc = db.collection('groups').document(group_id).get()
            if doc.exists:
                group = doc.to_dict()
                group['id'] = doc.id
                return group
            return None
        except Exception as e:
            return None
    
    @staticmethod
    def store_transaction(uid: str, tx_data: Dict):
        """Store crypto transaction in Firebase"""
        try:
            db.collection('transactions').add({
                'user_id': uid,
                'tx_hash': tx_data['tx_hash'],
                'from_address': tx_data['from_address'],
                'to_address': tx_data['to_address'],
                'amount_eth': tx_data['amount_eth'],
                'tokens_purchased': tx_data['tokens'],
                'package_name': tx_data['package'],
                'status': tx_data['status'],
                'timestamp': firestore.SERVER_TIMESTAMP,
                'transaction_type': 'token_purchase'
            })
            
            # Also store in user's transaction subcollection for easy access
            db.collection('users').document(uid).collection('transactions').add({
                'tx_hash': tx_data['tx_hash'],
                'amount_eth': tx_data['amount_eth'],
                'tokens_purchased': tx_data['tokens'],
                'package_name': tx_data['package'],
                'status': tx_data['status'],
                'timestamp': firestore.SERVER_TIMESTAMP
            })
            
        except Exception as e:
            st.error(f"Error storing transaction: {str(e)}")
    
    @staticmethod
    def get_user_transactions(uid: str) -> List[Dict]:
        """Get user's transaction history"""
        try:
            transactions = []
            
            # Try to get from user's subcollection first (faster)
            try:
                docs = db.collection('users').document(uid).collection('transactions').stream()
                for doc in docs:
                    tx = doc.to_dict()
                    tx['id'] = doc.id
                    transactions.append(tx)
                
                # Sort by timestamp if available
                if transactions and 'timestamp' in transactions[0]:
                    transactions.sort(key=lambda x: x.get('timestamp', datetime.datetime.min), reverse=True)
                
                if transactions:
                    return transactions
            except Exception as e:
                st.warning(f"Subcollection query failed: {str(e)}")
            
            # Fallback to main transactions collection
            docs = db.collection('transactions').where('user_id', '==', uid).stream()
            
            for doc in docs:
                tx = doc.to_dict()
                tx['id'] = doc.id
                transactions.append(tx)
            
            # Sort by timestamp if available, otherwise return as is
            if transactions and 'timestamp' in transactions[0]:
                transactions.sort(key=lambda x: x.get('timestamp', datetime.datetime.min), reverse=True)
            
            return transactions
        except Exception as e:
            st.error(f"Error getting transactions: {str(e)}")
            return []

# ===========================
# UI COMPONENTS
# ===========================

def render_auth_page():
    st.title("🌍 Wanderlust")
    st.markdown("### Connect with Travelers & Students from Around the World")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        tab1, tab2 = st.tabs(["🔐 Login", "✨ Sign Up"])
        
        with tab1:
            st.markdown("#### Welcome Back!")
            with st.form("login_form"):
                email = st.text_input("Email", placeholder="your.email@example.com")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Login", use_container_width=True, type="primary")
                
                if submit:
                    if email and password:
                        user = FirebaseDB.get_user_by_email(email)
                        if user:
                            st.session_state.user_id = user['uid']
                            st.session_state.user_email = user['email']
                            st.session_state.user_name = user['name']
                            st.session_state.tokens = user['tokens']
                            st.session_state.user_wallet_address = user.get('wallet_address')
                            st.session_state.view = 'home'
                            st.rerun()
                        else:
                            st.error("Invalid credentials!")
                    else:
                        st.warning("Please fill in all fields")
        
        with tab2:
            st.markdown("#### Create Your Account")
            with st.form("signup_form"):
                name = st.text_input("Full Name", placeholder="John Doe")
                email = st.text_input("Email", placeholder="your.email@example.com")
                wallet = st.text_input("ETH Wallet Address (Optional)", placeholder="0x...")
                password = st.text_input("Password", type="password", placeholder="Min. 6 characters")
                confirm_password = st.text_input("Confirm Password", type="password")
                submit = st.form_submit_button("Create Account", use_container_width=True, type="primary")
                
                if submit:
                    if not all([name, email, password, confirm_password]):
                        st.warning("Please fill in all required fields")
                    elif password != confirm_password:
                        st.error("Passwords don't match!")
                    elif len(password) < 6:
                        st.error("Password must be at least 6 characters")
                    else:
                        uid = FirebaseDB.create_user(email, password, name, wallet if wallet else None)
                        if uid:
                            st.success("✅ Account created successfully!")
                            time.sleep(1)
                            st.session_state.user_id = uid
                            st.session_state.user_email = email
                            st.session_state.user_name = name
                            st.session_state.tokens = 50
                            st.session_state.user_wallet_address = wallet if wallet else None
                            st.session_state.view = 'home'
                            st.rerun()

def render_home_page():
    st.title("🏠 Discover Groups")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown(f"### Welcome, {st.session_state.user_name}!")
    with col2:
        st.metric("💰 Your Tokens", st.session_state.tokens)
    with col3:
        if st.button("➕ Create Group", use_container_width=True):
            st.session_state.view = 'create_group'
            st.rerun()
    
    col1, col2 = st.columns([3, 1])
    with col1:
        search = st.text_input("🔍 Search groups", placeholder="Search by name or city...")
    with col2:
        if st.button("💳 Buy Tokens", use_container_width=True):
            st.session_state.view = 'buy_tokens'
            st.rerun()
    
    all_groups = FirebaseDB.get_all_groups()
    
    if search:
        all_groups = [g for g in all_groups if search.lower() in g['name'].lower() or search.lower() in g['city'].lower()]
    
    if all_groups:
        for group in all_groups:
            with st.container():
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"### {group['name']}")
                    st.markdown(f"📍 **{group['city']}** | 📅 {group['travel_date']} | 👥 {group['member_count']} members")
                    st.write(group['description'])
                
                with col2:
                    st.markdown(f"**Cost: {group['join_cost']} 🪙**")
                    
                    if st.session_state.user_id in group['members']:
                        if st.button("💬 Open Chat", key=f"open_{group['id']}", use_container_width=True):
                            st.session_state.selected_group_id = group['id']
                            st.session_state.view = 'chat'
                            st.rerun()
                    else:
                        if st.button("✨ Join Group", key=f"join_{group['id']}", use_container_width=True, type="primary"):
                            if st.session_state.tokens >= group['join_cost']:
                                if FirebaseDB.join_group(group['id'], st.session_state.user_id, st.session_state.user_name):
                                    new_tokens = st.session_state.tokens - group['join_cost']
                                    FirebaseDB.update_user_tokens(st.session_state.user_id, new_tokens)
                                    st.success("✅ Joined successfully!")
                                    time.sleep(1)
                                    st.rerun()
                            else:
                                st.error("Insufficient tokens!")
                
                st.divider()
    else:
        st.info("No groups found. Be the first to create one!")

def render_create_group_page():
    st.title("➕ Create New Group")
    
    if st.button("← Back to Home"):
        st.session_state.view = 'home'
        st.rerun()
    
    st.info("**Creating a group costs 20 tokens** 🪙")
    
    with st.form("create_group_form"):
        name = st.text_input("Group Name*", placeholder="e.g., Mumbai Adventurers")
        description = st.text_area("Description*", placeholder="Tell others about your group...")
        
        col1, col2 = st.columns(2)
        with col1:
            city = st.text_input("City*", placeholder="e.g., Mumbai")
        with col2:
            travel_date = st.date_input("Travel Date*", min_value=datetime.date.today())
        
        join_cost = st.slider("Joining Cost (tokens)", 5, 50, 10)
        
        submit = st.form_submit_button("Create Group", use_container_width=True, type="primary")
        
        if submit:
            if not all([name, description, city]):
                st.warning("Please fill in all required fields")
            elif st.session_state.tokens < 20:
                st.error("Insufficient tokens! You need 20 tokens to create a group.")
            else:
                group_data = {
                    'name': name,
                    'description': description,
                    'city': city,
                    'travel_date': str(travel_date),
                    'join_cost': join_cost
                }
                
                group_id = FirebaseDB.create_group(st.session_state.user_id, group_data)
                if group_id:
                    new_tokens = st.session_state.tokens - 20
                    FirebaseDB.update_user_tokens(st.session_state.user_id, new_tokens)
                    st.success("✅ Group created successfully!")
                    time.sleep(1)
                    st.session_state.view = 'home'
                    st.rerun()

def render_chat_page():
    group = FirebaseDB.get_group_details(st.session_state.selected_group_id)
    
    if not group:
        st.error("Group not found!")
        return
    
    # Header
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    with col1:
        if st.button("← Back"):
            st.session_state.view = 'home'
            st.session_state.selected_group_id = None
            st.session_state.in_call = False
            st.rerun()
        st.markdown(f"### 💬 {group['name']}")
    
    with col2:
        st.metric("👥 Members", group['member_count'])
    
    with col3:
        if not st.session_state.in_call:
            if st.button("📞 Voice Call", use_container_width=True):
                st.session_state.in_call = True
                st.session_state.call_type = 'audio'
                st.rerun()
    
    with col4:
        if not st.session_state.in_call:
            if st.button("📹 Video Call", use_container_width=True):
                st.session_state.in_call = True
                st.session_state.call_type = 'video'
                st.rerun()
    
    # Video/Audio Call Interface
    if st.session_state.in_call:
        st.markdown("---")
        
        col1, col2 = st.columns([4, 1])
        with col1:
            call_icon = "📹" if st.session_state.call_type == 'video' else "📞"
            st.success(f"{call_icon} {st.session_state.call_type.title()} Call Active - Room: {group['name']}")
        with col2:
            if st.button("❌ End Call", use_container_width=True):
                st.session_state.in_call = False
                st.session_state.call_type = None
                st.rerun()
        
        # Render Jitsi Meet call interface
        JitsiCall.render_video_call(
            st.session_state.selected_group_id, 
            group['name'],
            st.session_state.user_name,
            st.session_state.call_type
        )
        
        st.markdown("---")
    
    # Chat messages
    messages = FirebaseDB.get_messages(st.session_state.selected_group_id)
    
    chat_container = st.container(height=400)
    with chat_container:
        if messages:
            for msg in messages:
                sender = msg['sender_name']
                text = msg['message']
                
                if msg['sender_id'] == 'system':
                    st.info(text)
                elif msg['sender_id'] == st.session_state.user_id:
                    st.markdown(f"**You:** {text}")
                else:
                    st.markdown(f"**{sender}:** {text}")
        else:
            st.info("No messages yet. Start the conversation!")
    
    # Message input
    with st.form("message_form", clear_on_submit=True):
        col1, col2 = st.columns([5, 1])
        with col1:
            message = st.text_input("Type your message...", label_visibility="collapsed")
        with col2:
            send = st.form_submit_button("Send 📤", use_container_width=True)
        
        if send and message:
            FirebaseDB.send_message(
                st.session_state.selected_group_id,
                st.session_state.user_id,
                st.session_state.user_name,
                message
            )
            st.rerun()

def render_buy_tokens_page():
    st.title("💳 Buy Tokens with Crypto")
    
    if st.button("← Back to Home"):
        st.session_state.view = 'home'
        st.rerun()
    
    # Check Web3 connection
    if not WEB3_AVAILABLE:
        st.error("⚠️ Web3.py not installed! Run: `pip install web3`")
        return
    
    if not web3_payment.is_connected:
        st.error(f"⚠️ Not connected to Ganache! Make sure Ganache is running on {Web3Payment.GANACHE_URL}")
        st.info("💡 **Setup Instructions:**\n1. Start Ganache Desktop or CLI\n2. Make sure it's running on port 7545\n3. Copy an account address and private key from Ganache\n4. Refresh this page")
        return
    
    st.success(f"✅ Connected to Ganache network")
    
    # Display wallet info
    st.markdown("### 💼 Wallet Information")
    
    if st.session_state.user_wallet_address:
        user_balance = web3_payment.get_balance(st.session_state.user_wallet_address)
        st.markdown("#### 👤 Your Wallet")
        st.code(st.session_state.user_wallet_address)
        st.metric("Balance", f"{user_balance:.4f} ETH")
    else:
        st.warning("⚠️ No wallet connected")
        st.info("💡 You can add your wallet address during payment")
    
    st.markdown("---")
    st.markdown("### 🎁 Choose a Token Package")
    
    # Token packages
    col1, col2, col3 = st.columns(3)
    
    packages = [
        {"name": "Starter", "tokens": 50, "eth": 0.01, "popular": False},
        {"name": "Popular", "tokens": 150, "eth": 0.025, "popular": True},
        {"name": "Premium", "tokens": 500, "eth": 0.05, "popular": False}
    ]
    
    for col, package in zip([col1, col2, col3], packages):
        with col:
            with st.container():
                if package['popular']:
                    st.markdown("⭐ **MOST POPULAR** ⭐")
                
                st.markdown(f"### {package['name']}")
                st.markdown(f"## {package['tokens']} 🪙")
                st.markdown(f"### {package['eth']} ETH")
                st.markdown(f"*${package['eth'] * 2000:.0f} USD*")
                
                button_type = "primary" if package['popular'] else "secondary"
                if st.button(f"Buy {package['name']}", key=package['name'], use_container_width=True, type=button_type):
                    st.session_state.selected_package = package
                    st.session_state.show_payment_modal = True
                    st.rerun()
    
    # Payment Modal
    if st.session_state.get('show_payment_modal', False):
        package = st.session_state.selected_package
        
        st.markdown("---")
        st.markdown("### 💳 Complete Your Payment")
        
        st.info(f"🎯 **Purchase Summary:**\n- Package: **{package['name']}**\n- Tokens: **{package['tokens']} 🪙**\n- Price: **{package['eth']} ETH**")
        
        with st.form("crypto_payment_form"):
            st.markdown("#### 🔐 Enter Payment Details")
            
            st.warning("⚠️ **Security Note:** Your private key is used only for this transaction and is NOT stored anywhere.")
            
            default_address = st.session_state.user_wallet_address if st.session_state.user_wallet_address else ""
            from_address = st.text_input(
                "Your Wallet Address (From Ganache)", 
                value=default_address,
                placeholder="0x...",
                help="Copy this from Ganache accounts"
            )
            
            private_key = st.text_input(
                "Private Key", 
                type="password",
                placeholder="Enter private key from Ganache",
                help="Click the key icon in Ganache to copy your private key"
            )
            
            if from_address and web3_payment.w3.is_address(from_address):
                user_balance = web3_payment.get_balance(from_address)
                st.info(f"💰 Your Balance: **{user_balance:.4f} ETH**")
                
                total_needed = package['eth'] + 0.001
                if user_balance < total_needed:
                    st.error(f"⚠️ Insufficient balance! You need at least **{total_needed:.4f} ETH** (includes gas fees)")
            
            st.markdown("---")
            
            col1, col2 = st.columns(2)
            with col1:
                confirm = st.form_submit_button("✅ Confirm Payment", use_container_width=True, type="primary")
            with col2:
                cancel = st.form_submit_button("❌ Cancel", use_container_width=True)
            
            if cancel:
                st.session_state.show_payment_modal = False
                if 'selected_package' in st.session_state:
                    del st.session_state.selected_package
                st.rerun()
            
            if confirm:
                if not from_address or not private_key:
                    st.error("❌ Please provide both wallet address and private key!")
                elif not web3_payment.w3.is_address(from_address):
                    st.error("❌ Invalid wallet address format!")
                else:
                    with st.spinner("🔄 Processing payment on blockchain..."):
                        tx_hash = web3_payment.send_payment(
                            from_address=from_address,
                            private_key=private_key,
                            amount_eth=package['eth']
                        )
                        
                        if tx_hash:
                            tx_details = web3_payment.verify_transaction(tx_hash)
                            
                            if tx_details and tx_details['status'] == 'success':
                                new_tokens = st.session_state.tokens + package['tokens']
                                FirebaseDB.update_user_tokens(st.session_state.user_id, new_tokens)
                                
                                if not st.session_state.user_wallet_address:
                                    db.collection('users').document(st.session_state.user_id).update({
                                        'wallet_address': from_address
                                    })
                                    st.session_state.user_wallet_address = from_address
                                
                                tx_data = {
                                    'tx_hash': tx_hash,
                                    'from_address': from_address,
                                    'to_address': Web3Payment.VENDOR_WALLET_ADDRESS,
                                    'amount_eth': float(package['eth']),
                                    'tokens': package['tokens'],
                                    'package': package['name'],
                                    'status': 'success'
                                }
                                FirebaseDB.store_transaction(st.session_state.user_id, tx_data)
                                
                                st.balloons()
                                st.success(f"✅ **Payment Successful!**")
                                st.success(f"🎉 **{package['tokens']} tokens** have been added to your account!")
                                st.info(f"📝 Transaction Hash: `{tx_hash}`")
                                
                                time.sleep(3)
                                st.session_state.show_payment_modal = False
                                if 'selected_package' in st.session_state:
                                    del st.session_state.selected_package
                                st.rerun()
                            else:
                                st.error("❌ Transaction verification failed!")
    
    st.markdown("---")
    st.markdown("### 📜 Your Transaction History")
    
    # Add a refresh button
    col1, col2 = st.columns([3, 1])
    with col1:
        st.write("")
    with col2:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()
    
    transactions = FirebaseDB.get_user_transactions(st.session_state.user_id)
    
    # Debug info
    st.caption(f"Found {len(transactions)} transaction(s)")
    
    if transactions:
        st.success(f"Total Transactions: **{len(transactions)}**")
        
        total_tokens = sum(tx['tokens_purchased'] for tx in transactions)
        total_eth = sum(tx['amount_eth'] for tx in transactions)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Tokens Purchased", f"{total_tokens} 🪙")
        with col2:
            st.metric("Total ETH Spent", f"{total_eth:.4f} ETH")
        
        st.markdown("---")
        
        for i, tx in enumerate(transactions, 1):
            with st.expander(f"🔗 Transaction #{i}: {tx['package_name']} - {tx['tokens_purchased']} tokens", expanded=i==1):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Package:** {tx['package_name']}")
                    st.write(f"**Tokens:** {tx['tokens_purchased']} 🪙")
                    st.write(f"**Amount:** {tx['amount_eth']} ETH")
                    status_emoji = "✅" if tx['status'] == 'success' else "❌"
                    st.write(f"**Status:** {status_emoji} {tx['status'].upper()}")
                
                with col2:
                    st.write(f"**Transaction Hash:**")
                    st.code(tx['tx_hash'], language="text")
                    if 'from_address' in tx:
                        st.write(f"**From:** `{tx['from_address'][:10]}...{tx['from_address'][-8:]}`")
                    if 'to_address' in tx:
                        st.write(f"**To:** `{tx['to_address'][:10]}...{tx['to_address'][-8:]}`")
    else:
        st.info("💡 No transactions yet. Purchase tokens to get started!")

def render_sidebar():
    with st.sidebar:
        st.title("🌍 Wanderlust")
        st.markdown("---")
        
        if st.session_state.user_id:
            st.markdown(f"**{st.session_state.user_name}**")
            st.markdown(f"💰 Tokens: **{st.session_state.tokens}**")
            
            if st.session_state.user_wallet_address and web3_payment and web3_payment.is_connected:
                balance = web3_payment.get_balance(st.session_state.user_wallet_address)
                st.markdown(f"💼 ETH: **{balance:.4f}**")
            
            st.markdown("---")
            
            if st.button("🏠 Home", use_container_width=True):
                st.session_state.view = 'home'
                st.rerun()
            
            if st.button("👥 My Groups", use_container_width=True):
                st.session_state.view = 'my_groups'
                st.rerun()
            
            if st.button("➕ Create Group", use_container_width=True):
                st.session_state.view = 'create_group'
                st.rerun()
            
            if st.button("💳 Buy Tokens", use_container_width=True):
                st.session_state.view = 'buy_tokens'
                st.rerun()
            
            if st.button("📜 Transactions", use_container_width=True):
                st.session_state.view = 'transactions'
                st.rerun()
            
            st.markdown("---")
            
            if st.button("🚪 Logout", use_container_width=True):
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()

def render_my_groups_page():
    st.title("👥 My Groups")
    
    my_groups = FirebaseDB.get_user_groups(st.session_state.user_id)
    
    if my_groups:
        for group in my_groups:
            with st.container():
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"### {group['name']}")
                    st.markdown(f"📍 {group['city']} | 📅 {group['travel_date']} | 👥 {group['member_count']} members")
                
                with col2:
                    if st.button("💬 Open Chat", key=f"mygroup_{group['id']}", use_container_width=True):
                        st.session_state.selected_group_id = group['id']
                        st.session_state.view = 'chat'
                        st.rerun()
                
                st.divider()
    else:
        st.info("You haven't joined any groups yet!")

def render_transactions_page():
    st.title("📜 Transaction History")
    
    if st.button("← Back to Home"):
        st.session_state.view = 'home'
        st.rerun()
    
    transactions = FirebaseDB.get_user_transactions(st.session_state.user_id)
    
    if transactions:
        st.success(f"Total Transactions: {len(transactions)}")
        
        for i, tx in enumerate(transactions, 1):
            with st.container():
                col1, col2, col3 = st.columns([2, 2, 1])
                
                with col1:
                    st.markdown(f"**#{i}. {tx.get('package_name', 'Unknown')} Package**")
                    st.caption(f"Transaction: `{tx.get('tx_hash', 'N/A')[:20]}...`")
                
                with col2:
                    st.markdown(f"**{tx.get('tokens_purchased', 0)} 🪙 | {tx.get('amount_eth', 0)} ETH**")
                    status = tx.get('status', 'unknown')
                    status_color = "🟢" if status == 'success' else "🔴"
                    st.caption(f"{status_color} Status: {status.upper()}")
                
                with col3:
                    if st.button("View", key=f"view_tx_{i}", use_container_width=True):
                        st.session_state.selected_tx = tx
                
                st.divider()
        
        if 'selected_tx' in st.session_state and st.session_state.selected_tx:
            tx = st.session_state.selected_tx
            
            st.markdown("---")
            st.markdown("### 🔍 Transaction Details")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**Package:** {tx.get('package_name', 'N/A')}")
                st.write(f"**Tokens Purchased:** {tx.get('tokens_purchased', 0)} 🪙")
                st.write(f"**Amount:** {tx.get('amount_eth', 0)} ETH")
                st.write(f"**Status:** {tx.get('status', 'unknown').upper()}")
            
            with col2:
                st.write(f"**Transaction Hash:**")
                st.code(tx.get('tx_hash', 'N/A'))
                
                if 'from_address' in tx:
                    st.write(f"**From Address:**")
                    st.code(tx['from_address'])
                
                if 'to_address' in tx:
                    st.write(f"**To Address:**")
                    st.code(tx['to_address'])
            
            if st.button("Close Details"):
                st.session_state.selected_tx = None
                st.rerun()
    else:
        st.info("No transactions yet. Buy some tokens to get started!")

# ===========================
# MAIN APP
# ===========================

def main():
    st.set_page_config(
        page_title="Wanderlust - Travel Community",
        page_icon="🌍",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.markdown("""
        <style>
        .stButton>button {
            border-radius: 8px;
        }
        .stTextInput>div>div>input {
            border-radius: 8px;
        }
        </style>
    """, unsafe_allow_html=True)
    
    if st.session_state.user_id:
        render_sidebar()
    
    if st.session_state.view == 'auth':
        render_auth_page()
    elif st.session_state.view == 'home':
        render_home_page()
    elif st.session_state.view == 'create_group':
        render_create_group_page()
    elif st.session_state.view == 'chat':
        render_chat_page()
    elif st.session_state.view == 'buy_tokens':
        render_buy_tokens_page()
    elif st.session_state.view == 'my_groups':
        render_my_groups_page()
    elif st.session_state.view == 'transactions':
        render_transactions_page()

if __name__ == "__main__":
    main()