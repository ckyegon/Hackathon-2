// AI Study Buddy - JavaScript Application
class StudyBuddy {
    constructor() {
        this.currentCards = [];
        this.currentCardIndex = 0;
        this.savedCards = JSON.parse(localStorage.getItem('savedCards')) || [];
        this.isFlipped = false;
        this.currentUser = null;
        this.subscriptionPlans = null;
        
        this.initializeEventListeners();
        this.loadSavedCards();
        this.checkAuthStatus();
    }

    initializeEventListeners() {
        // Generate cards button
        document.getElementById('generateCards').addEventListener('click', () => {
            this.generateFlashcards();
        });

        // Navigation buttons
        document.getElementById('prevCard').addEventListener('click', () => {
            this.previousCard();
        });

        document.getElementById('nextCard').addEventListener('click', () => {
            this.nextCard();
        });

        // Save cards button
        document.getElementById('saveCards').addEventListener('click', () => {
            this.saveCurrentCards();
        });

        // New cards button
        document.getElementById('newCards').addEventListener('click', () => {
            this.showInputSection();
        });

        // Back to generate button
        document.getElementById('backToGenerate').addEventListener('click', () => {
            this.showInputSection();
        });

        // Modal controls
        document.getElementById('flipCard').addEventListener('click', () => {
            this.flipModalCard();
        });

        document.getElementById('closeModal').addEventListener('click', () => {
            this.closeModal();
        });

        // Close modal when clicking outside
        document.getElementById('flashcardModal').addEventListener('click', (e) => {
            if (e.target.id === 'flashcardModal') {
                this.closeModal();
            }
        });

        // Auth buttons
        const loginBtn = document.getElementById('loginBtn');
        const signupBtn = document.getElementById('signupBtn');
        if (loginBtn) loginBtn.addEventListener('click', () => this.openLoginModal());
        if (signupBtn) signupBtn.addEventListener('click', () => this.openSignupModal());

        // Close auth modals
        const closeLogin = document.getElementById('closeLoginModal');
        const closeSignup = document.getElementById('closeSignupModal');
        if (closeLogin) closeLogin.addEventListener('click', () => this.hideModal('loginModal'));
        if (closeSignup) closeSignup.addEventListener('click', () => this.hideModal('signupModal'));

        // Switch between auth modals
        const showSignup = document.getElementById('showSignup');
        const showLogin = document.getElementById('showLogin');
        if (showSignup) showSignup.addEventListener('click', (e) => { e.preventDefault(); this.openSignupModal(); });
        if (showLogin) showLogin.addEventListener('click', (e) => { e.preventDefault(); this.openLoginModal(); });

        // Auth form submits
        const loginForm = document.getElementById('loginForm');
        const signupForm = document.getElementById('signupForm');
        if (loginForm) loginForm.addEventListener('submit', (e) => this.handleLogin(e));
        if (signupForm) signupForm.addEventListener('submit', (e) => this.handleSignup(e));

        // User menu dropdown and actions
        const userDropdownBtn = document.getElementById('userDropdownBtn');
        const dropdownMenu = document.getElementById('dropdownMenu');
        if (userDropdownBtn && dropdownMenu) {
            userDropdownBtn.addEventListener('click', () => dropdownMenu.classList.toggle('show'));
            document.addEventListener('click', (e) => {
                if (!userDropdownBtn.contains(e.target) && !dropdownMenu.contains(e.target)) {
                    dropdownMenu.classList.remove('show');
                }
            });
        }
        const logoutLink = document.getElementById('logoutLink');
        const subscriptionLink = document.getElementById('subscriptionLink');
        const profileLink = document.getElementById('profileLink');
        const closeSubscription = document.getElementById('closeSubscriptionModal');
        if (logoutLink) logoutLink.addEventListener('click', (e) => { e.preventDefault(); this.logout(); });
        if (subscriptionLink) subscriptionLink.addEventListener('click', (e) => { e.preventDefault(); this.openSubscriptionModal(); });
        if (profileLink) profileLink.addEventListener('click', (e) => { e.preventDefault(); this.openProfileModal(); });
        const closeProfile = document.getElementById('closeProfileModal');
        if (closeProfile) closeProfile.addEventListener('click', () => this.hideModal('profileModal'));
        if (closeSubscription) closeSubscription.addEventListener('click', () => this.hideModal('subscriptionModal'));
    }

    async generateFlashcards() {
        const studyNotes = document.getElementById('studyNotes').value.trim();
        
        if (!studyNotes) {
            this.showMessage('Please enter some study notes first!', 'error');
            return;
        }

        this.showLoading(true);
        
        try {
            // Call Flask backend API
            const response = await fetch('/api/generate-flashcards', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    study_notes: studyNotes
                })
            });

            const data = await response.json();
            
            if (data.success) {
                this.currentCards = data.flashcards;
                this.currentCardIndex = 0;
                this.displayFlashcards();
                this.showFlashcardsSection();
                this.showMessage(data.message || 'Flashcards generated successfully!', 'success');
            } else {
                throw new Error(data.error || 'Failed to generate flashcards');
            }
        } catch (error) {
            // Handle daily limit
            if (error && error.message && error.message.includes('Daily limit')) {
                this.showMessage('Daily limit reached. Upgrade to continue.', 'error');
                this.openSubscriptionModal();
                this.showLoading(false);
                return;
            }
            this.showMessage('Error generating flashcards. Please try again.', 'error');
            console.error('Error:', error);
            
            // Fallback to simulation if backend is not available
            console.log('Falling back to simulation mode...');
            const flashcards = await this.simulateAIGeneration(studyNotes);
            this.currentCards = flashcards;
            this.currentCardIndex = 0;
            this.displayFlashcards();
            this.showFlashcardsSection();
            this.showMessage('Flashcards generated (offline mode)', 'success');
        } finally {
            this.showLoading(false);
        }
    }

    // Simulate AI generation (replace with actual API call)
    async simulateAIGeneration(studyNotes) {
        // Simulate API delay
        await new Promise(resolve => setTimeout(resolve, 2000));
        
        // Generate sample flashcards based on content
        const sampleCards = [
            {
                question: "What is the main topic discussed in your study notes?",
                answer: "Based on your notes, the main topic appears to be related to the key concepts you've outlined."
            },
            {
                question: "What are the key points or principles mentioned?",
                answer: "The key points include the main concepts, definitions, and important relationships you've documented."
            },
            {
                question: "How do the different concepts relate to each other?",
                answer: "The concepts are interconnected through the relationships and dependencies you've described in your notes."
            },
            {
                question: "What would be a practical application of this knowledge?",
                answer: "This knowledge can be applied in real-world scenarios based on the examples and use cases in your study material."
            },
            {
                question: "What are the most important takeaways from this material?",
                answer: "The most important takeaways are the core concepts and their practical implications that you've highlighted."
            }
        ];

        // In a real implementation, you would send studyNotes to your Flask backend
        // which would then call the Hugging Face API to generate questions
        return sampleCards;
    }

    displayFlashcards() {
        const container = document.getElementById('flashcardsContainer');
        container.innerHTML = '';

        if (this.currentCards.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-layer-group"></i>
                    <h3>No flashcards generated</h3>
                    <p>Click "Generate Flashcards" to create your study cards</p>
                </div>
            `;
            return;
        }

        const currentCard = this.currentCards[this.currentCardIndex];
        const flashcard = document.createElement('div');
        flashcard.className = 'flashcard';
        flashcard.innerHTML = `
            <div class="card-front">
                <h3>Question</h3>
                <p>${currentCard.question}</p>
            </div>
            <div class="card-back">
                <h3>Answer</h3>
                <p>${currentCard.answer}</p>
            </div>
        `;

        // Add click to flip functionality
        flashcard.addEventListener('click', () => {
            flashcard.classList.toggle('flipped');
        });

        container.appendChild(flashcard);
        this.updateNavigation();
    }

    updateNavigation() {
        const prevBtn = document.getElementById('prevCard');
        const nextBtn = document.getElementById('nextCard');
        const counter = document.getElementById('cardCounter');

        prevBtn.disabled = this.currentCardIndex === 0;
        nextBtn.disabled = this.currentCardIndex === this.currentCards.length - 1;
        counter.textContent = `${this.currentCardIndex + 1} / ${this.currentCards.length}`;
    }

    previousCard() {
        if (this.currentCardIndex > 0) {
            this.currentCardIndex--;
            this.displayFlashcards();
        }
    }

    nextCard() {
        if (this.currentCardIndex < this.currentCards.length - 1) {
            this.currentCardIndex++;
            this.displayFlashcards();
        }
    }

    async saveCurrentCards() {
        if (this.currentCards.length === 0) {
            this.showMessage('No cards to save!', 'error');
            return;
        }

        const title = prompt('Enter a title for this flashcard set:');
        if (!title) return;

        try {
            // Try to save to backend first
            const response = await fetch('/api/save-flashcards', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    title: title,
                    cards: this.currentCards
                })
            });

            const data = await response.json();
            
            if (data.success) {
                this.showMessage(data.message || 'Flashcards saved successfully!', 'success');
                // Also save to local storage as backup
                const cardSet = {
                    id: data.flashcard_set.id,
                    title: title,
                    cards: [...this.currentCards],
                    createdAt: new Date().toLocaleDateString()
                };
                this.savedCards.push(cardSet);
                localStorage.setItem('savedCards', JSON.stringify(this.savedCards));
                this.loadSavedCards();
            } else {
                throw new Error(data.error || 'Failed to save flashcards');
            }
        } catch (error) {
            console.error('Backend save failed, using local storage:', error);
            
            // Fallback to local storage
            const cardSet = {
                id: Date.now(),
                title: title,
                cards: [...this.currentCards],
                createdAt: new Date().toLocaleDateString()
            };

            this.savedCards.push(cardSet);
            localStorage.setItem('savedCards', JSON.stringify(this.savedCards));
            this.loadSavedCards();
            this.showMessage('Flashcards saved locally!', 'success');
        }
    }

    loadSavedCards() {
        const libraryGrid = document.getElementById('libraryGrid');
        
        if (this.savedCards.length === 0) {
            libraryGrid.innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-bookmark"></i>
                    <h3>No saved flashcards</h3>
                    <p>Generate and save your first flashcard set to see it here</p>
                </div>
            `;
            return;
        }

        libraryGrid.innerHTML = this.savedCards.map(cardSet => `
            <div class="library-card" onclick="studyBuddy.openCardSet(${cardSet.id})">
                <h3>${cardSet.title}</h3>
                <p>Created: ${cardSet.createdAt}</p>
                <div class="card-count">${cardSet.cards.length} cards</div>
            </div>
        `).join('');
    }

    openCardSet(cardSetId) {
        const cardSet = this.savedCards.find(set => set.id === cardSetId);
        if (cardSet) {
            this.currentCards = cardSet.cards;
            this.currentCardIndex = 0;
            this.displayFlashcards();
            this.showFlashcardsSection();
        }
    }

    showInputSection() {
        document.getElementById('input-section').style.display = 'block';
        document.getElementById('flashcardsSection').style.display = 'none';
        document.getElementById('librarySection').style.display = 'none';
    }

    showFlashcardsSection() {
        document.getElementById('input-section').style.display = 'none';
        document.getElementById('flashcardsSection').style.display = 'block';
        document.getElementById('librarySection').style.display = 'none';
    }

    showLibrarySection() {
        document.getElementById('input-section').style.display = 'none';
        document.getElementById('flashcardsSection').style.display = 'none';
        document.getElementById('librarySection').style.display = 'block';
    }

    showLoading(show) {
        const loading = document.getElementById('loading');
        const generateBtn = document.getElementById('generateCards');
        
        if (show) {
            loading.style.display = 'flex';
            generateBtn.disabled = true;
        } else {
            loading.style.display = 'none';
            generateBtn.disabled = false;
        }
    }

    showMessage(message, type) {
        // Remove existing messages
        const existingMessages = document.querySelectorAll('.message');
        existingMessages.forEach(msg => msg.remove());

        // Create new message
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${type}`;
        messageDiv.textContent = message;

        // Insert after input actions
        const inputActions = document.querySelector('.input-actions');
        inputActions.appendChild(messageDiv);

        // Auto-remove after 3 seconds
        setTimeout(() => {
            messageDiv.remove();
        }, 3000);
    }

    // Modal functions
    openModal(question, answer) {
        document.getElementById('modalQuestion').textContent = question;
        document.getElementById('modalAnswer').textContent = answer;
        document.getElementById('modalFlashcard').classList.remove('flipped');
        document.getElementById('flashcardModal').style.display = 'block';
        this.isFlipped = false;
    }

    closeModal() {
        document.getElementById('flashcardModal').style.display = 'none';
    }

    flipModalCard() {
        const modalCard = document.getElementById('modalFlashcard');
        modalCard.classList.toggle('flipped');
        this.isFlipped = !this.isFlipped;
    }

    // ===== Auth & Session =====
    async checkAuthStatus() {
        try {
            const res = await fetch('/api/auth/verify-session');
            if (!res.ok) throw new Error('No session');
            const data = await res.json();
            if (data.valid) {
                this.currentUser = data.user;
                this.updateHeaderUI(true, data.user);
            } else {
                this.updateHeaderUI(false);
            }
        } catch (_) {
            this.updateHeaderUI(false);
        }
    }

    updateHeaderUI(isLoggedIn, user = null) {
        const authButtons = document.getElementById('authButtons');
        const userMenu = document.getElementById('userMenu');
        const userName = document.getElementById('userName');
        const planBadge = document.getElementById('planBadge');
        if (isLoggedIn) {
            if (authButtons) authButtons.style.display = 'none';
            if (userMenu) userMenu.style.display = 'block';
            if (userName && user) userName.textContent = `Welcome, ${user.username}!`;
            if (planBadge) {
                planBadge.style.display = 'inline-flex';
                const tier = (user.subscription_tier || 'free').toLowerCase();
                planBadge.textContent = tier.charAt(0).toUpperCase() + tier.slice(1);
                planBadge.classList.remove('badge-free', 'badge-premium', 'badge-pro');
                if (tier === 'premium') planBadge.classList.add('badge-premium');
                else if (tier === 'pro') planBadge.classList.add('badge-pro');
                else planBadge.classList.add('badge-free');
            }
        } else {
            if (authButtons) authButtons.style.display = 'flex';
            if (userMenu) userMenu.style.display = 'none';
            if (planBadge) planBadge.style.display = 'none';
            this.currentUser = null;
        }
    }

    openLoginModal() {
        this.showModal('loginModal');
    }

    openSignupModal() {
        this.showModal('signupModal');
    }

    showModal(id) {
        const el = document.getElementById(id);
        if (el) el.style.display = 'block';
    }

    hideModal(id) {
        const el = document.getElementById(id);
        if (el) el.style.display = 'none';
    }

    async handleSignup(e) {
        e.preventDefault();
        const form = e.target;
        const payload = {
            first_name: form.first_name.value.trim(),
            last_name: form.last_name.value.trim(),
            username: form.username.value.trim(),
            email: form.email.value.trim(),
            password: form.password.value
        };
        try {
            const res = await fetch('/api/auth/register', {
                method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (!res.ok || !data.success) throw new Error(data.message || 'Signup failed');
            this.hideModal('signupModal');
            this.showMessage('Signup successful! Please verify your email, then login.', 'success');
            this.openLoginModal();
        } catch (err) {
            this.showMessage(err.message, 'error');
        }
    }

    async handleLogin(e) {
        e.preventDefault();
        const form = e.target;
        const payload = {
            username_or_email: form.username_or_email.value.trim(),
            password: form.password.value
        };
        try {
            const res = await fetch('/api/auth/login', {
                method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
            });
            const data = await res.json();
            if (!res.ok || !data.success) throw new Error(data.message || 'Login failed');
            this.currentUser = data.user;
            this.updateHeaderUI(true, data.user);
            this.hideModal('loginModal');
            this.showMessage('Logged in successfully', 'success');
        } catch (err) {
            this.showMessage(err.message, 'error');
        }
    }

    async logout() {
        try {
            await fetch('/api/auth/logout', { method: 'POST' });
            this.updateHeaderUI(false);
            this.showMessage('Logged out', 'success');
        } catch (_) {}
    }

    // ===== Subscription / Payments =====
    async openSubscriptionModal() {
        try {
            const res = await fetch('/api/payment/plans');
            const data = await res.json();
            if (!data.success) throw new Error('Failed to load plans');
            this.subscriptionPlans = data.plans;
            this.renderPlans();
            this.showModal('subscriptionModal');
        } catch (err) {
            this.showMessage(err.message, 'error');
        }
    }

    // ===== Profile =====
    async openProfileModal() {
        if (!this.currentUser) {
            this.openLoginModal();
            return;
        }
        try {
            // Attempt to get subscription status to enrich profile view
            let sub = null;
            try {
                const res = await fetch('/api/payment/subscription');
                if (res.ok) sub = await res.json();
            } catch (_) {}

            const profileHtml = `
                <div class="profile-row">
                    <div class="profile-item">
                        <label>Username</label>
                        <div class="value">${this.currentUser.username}</div>
                    </div>
                    <div class="profile-item">
                        <label>Email</label>
                        <div class="value">${this.currentUser.email || '-'}</div>
                    </div>
                    <div class="profile-item">
                        <label>Plan</label>
                        <div class="value">${sub && sub.subscription ? sub.subscription.tier : (this.currentUser.subscription_tier || 'free')}</div>
                    </div>
                    <div class="profile-item">
                        <label>Expires</label>
                        <div class="value">${sub && sub.subscription && sub.subscription.expires_at ? new Date(sub.subscription.expires_at).toLocaleString() : '-'}</div>
                    </div>
                </div>
                <div class="form-actions" style="margin-top:20px;">
                    <button class="btn btn-primary" id="manageSubBtn"><i class="fas fa-crown"></i> Manage Subscription</button>
                </div>
            `;
            const container = document.getElementById('profileContent');
            if (container) container.innerHTML = profileHtml;
            this.showModal('profileModal');
            const manageBtn = document.getElementById('manageSubBtn');
            if (manageBtn) manageBtn.addEventListener('click', () => {
                this.hideModal('profileModal');
                this.openSubscriptionModal();
            });
        } catch (err) {
            this.showMessage('Failed to load profile', 'error');
        }
    }

    renderPlans() {
        const container = document.getElementById('subscriptionPlans');
        if (!container || !this.subscriptionPlans) return;
        const entries = Object.entries(this.subscriptionPlans);
        container.innerHTML = entries.map(([key, plan], idx) => `
            <div class="plan-card ${key === 'pro' ? 'featured' : ''}">
                <div class="plan-name">${plan.name}</div>
                <div class="plan-price">${plan.price} <span class="plan-currency">${plan.currency}</span></div>
                <div class="plan-duration">Per ${plan.duration_days} days</div>
                <ul class="plan-features">
                    ${plan.features.map(f => `<li><i class=\"fas fa-check\"></i>${f}</li>`).join('')}
                </ul>
                <button class="btn btn-primary plan-button" data-tier="${key}">Choose ${plan.name}</button>
            </div>
        `).join('');
        container.querySelectorAll('.plan-button').forEach(btn => {
            btn.addEventListener('click', (e) => this.createPayment(e.target.getAttribute('data-tier')));
        });
    }

    async createPayment(subscription_tier) {
        try {
            const res = await fetch('/api/payment/create-payment', {
                method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ subscription_tier })
            });
            const data = await res.json();
            if (!res.ok || !data.success) throw new Error(data.message || 'Payment init failed');
            this.hideModal('subscriptionModal');
            // Redirect to payment url (IntaSend invoice)
            if (data.payment_url) {
                window.location.href = data.payment_url;
            } else {
                this.showMessage('Payment initiated. Follow the instructions sent to your device.', 'success');
            }
        } catch (err) {
            this.showMessage(err.message, 'error');
        }
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.studyBuddy = new StudyBuddy();
});

// Add some sample functionality for demonstration
document.addEventListener('DOMContentLoaded', () => {
    // Add sample text to textarea for demo
    const sampleText = `Sample Study Notes:

Photosynthesis is the process by which plants convert light energy into chemical energy. This process occurs in the chloroplasts of plant cells and involves two main stages: the light-dependent reactions and the Calvin cycle.

In the light-dependent reactions, chlorophyll absorbs light energy and converts it into chemical energy in the form of ATP and NADPH. These reactions take place in the thylakoid membranes of the chloroplasts.

The Calvin cycle, also known as the light-independent reactions, uses the ATP and NADPH produced in the light-dependent reactions to convert carbon dioxide into glucose. This cycle occurs in the stroma of the chloroplasts.

The overall equation for photosynthesis is:
6CO2 + 6H2O + light energy → C6H12O6 + 6O2

This process is crucial for life on Earth as it produces oxygen and provides the foundation for most food chains.`;

    const textarea = document.getElementById('studyNotes');
    textarea.placeholder = 'Paste your study material here... (lecture notes, textbook content, articles, etc.)\n\nOr try the sample text by clicking "Generate Flashcards"!';
    
    // Add a demo button
    const demoBtn = document.createElement('button');
    demoBtn.className = 'btn btn-outline';
    demoBtn.innerHTML = '<i class="fas fa-play"></i> Try Demo';
    demoBtn.style.marginLeft = '10px';
    
    demoBtn.addEventListener('click', () => {
        textarea.value = sampleText;
        textarea.focus();
    });
    
    document.querySelector('.input-actions').appendChild(demoBtn);
});