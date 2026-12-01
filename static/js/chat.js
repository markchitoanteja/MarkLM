/* =========================================================
   KUYA MARK WI-FI — WEBSITE + MARKLM CHAT
   ========================================================= */

document.addEventListener('DOMContentLoaded', () => {
    const navbar = document.querySelector('.site-navbar');
    const menu = document.getElementById('siteMenu');
    const scrollTopButton = document.getElementById('scrollToTop');
    const navLinks = [...document.querySelectorAll('.site-navbar .nav-link[href^="#"]')];

    // Navbar state and scroll-to-top
    const updateScrollUI = () => {
        const y = window.scrollY;
        navbar?.classList.toggle('scrolled', y > 30);
        scrollTopButton?.classList.toggle('show', y > 450);
    };
    window.addEventListener('scroll', updateScrollUI, { passive: true });
    updateScrollUI();

    scrollTopButton?.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
    });

    // Close mobile navigation after selecting a section
    navLinks.forEach(link => {
        link.addEventListener('click', () => {
            if (menu?.classList.contains('show')) {
                bootstrap.Collapse.getOrCreateInstance(menu).hide();
            }
        });
    });

    // Reveal sections as they enter the viewport
    const revealItems = document.querySelectorAll('.reveal');
    if ('IntersectionObserver' in window) {
        const revealObserver = new IntersectionObserver(entries => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    revealObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12, rootMargin: '0px 0px -35px 0px' });
        revealItems.forEach(item => revealObserver.observe(item));
    } else {
        revealItems.forEach(item => item.classList.add('is-visible'));
    }

    // Highlight the current navigation section
    const sections = [...document.querySelectorAll('main section[id]')];
    if ('IntersectionObserver' in window) {
        const sectionObserver = new IntersectionObserver(entries => {
            entries.forEach(entry => {
                if (!entry.isIntersecting) return;
                navLinks.forEach(link => {
                    const active = link.getAttribute('href') === `#${entry.target.id}`;
                    link.classList.toggle('active', active);
                });
            });
        }, { rootMargin: '-30% 0px -60% 0px' });
        sections.forEach(section => sectionObserver.observe(section));
    }

    // Certificate modal
    const certificateModal = document.getElementById('certificateModal');
    certificateModal?.addEventListener('show.bs.modal', event => {
        const trigger = event.relatedTarget;
        if (!trigger) return;
        const image = document.getElementById('certificateImage');
        const title = document.getElementById('certificateTitle');
        image.src = trigger.getAttribute('data-image') || '';
        image.alt = trigger.getAttribute('data-title') || 'Business certificate';
        title.textContent = trigger.getAttribute('data-title') || 'Business document';
    });

    initMarkLMChat();
});


function initMarkLMChat() {
    const toggle = document.getElementById('marklm-toggle');
    const panel = document.getElementById('marklm-panel');
    const close = document.getElementById('marklm-close');
    const form = document.getElementById('marklm-form');
    const input = document.getElementById('marklm-input');
    const sendButton = document.getElementById('marklm-send');
    const messages = document.getElementById('marklm-messages');
    const suggestions = document.getElementById('marklm-suggestions');

    if (!toggle || !panel || !form || !input || !sendButton || !messages) return;

    // Change this if the Flask API is hosted on a separate domain.
    const MARKLM_API_URL = '/api/chat';

    const CONTACT = {
        mobile: '+63 951 181 6599',
        mobileHref: 'tel:+639511816599',
        telephone: '055 857 3959',
        telephoneHref: 'tel:0558573959',
        email: '00anteja23@gmail.com',
        emailHref: 'mailto:00anteja23@gmail.com',
        website: 'kuyamarkwifi.com',
        websiteHref: 'https://kuyamarkwifi.com',
        facebook: 'facebook.com/markchito',
        facebookHref: 'https://www.facebook.com/markchito',
        location: 'Barangay Dao, Oras, Eastern Samar'
    };

    let isSending = false;

    const openChat = () => {
        panel.hidden = false;
        toggle.setAttribute('aria-expanded', 'true');
        window.setTimeout(() => input.focus(), 80);
    };

    const closeChat = (returnFocus = true) => {
        panel.hidden = true;
        toggle.setAttribute('aria-expanded', 'false');
        if (returnFocus) toggle.focus();
    };

    toggle.addEventListener('click', () => {
        panel.hidden ? openChat() : closeChat(false);
    });
    close?.addEventListener('click', () => closeChat(true));

    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && !panel.hidden) closeChat(true);
    });

    function scrollMessages() {
        messages.scrollTop = messages.scrollHeight;
    }

    function addMessage(text, sender = 'bot') {
        const row = document.createElement('div');
        row.className = `marklm-message marklm-${sender}`;

        if (sender === 'bot') {
            const avatar = document.createElement('div');
            avatar.className = 'marklm-message-avatar';
            const icon = document.createElement('i');
            icon.className = 'bi bi-robot';
            avatar.appendChild(icon);
            row.appendChild(avatar);
        }

        const bubble = document.createElement('div');
        bubble.className = 'marklm-bubble';
        bubble.textContent = String(text ?? '');
        row.appendChild(bubble);
        messages.appendChild(row);
        scrollMessages();
        return row;
    }

    function addContactCard() {
        const card = document.createElement('div');
        card.className = 'marklm-contact-card';

        const heading = document.createElement('div');
        heading.className = 'marklm-contact-heading';
        const headingIcon = document.createElement('i');
        headingIcon.className = 'bi bi-headset';
        const headingText = document.createElement('strong');
        headingText.textContent = 'Contact Kuya Mark Wi-Fi';
        heading.append(headingIcon, headingText);
        card.appendChild(heading);

        const intro = document.createElement('p');
        intro.textContent = 'For assistance with this inquiry, please contact us directly:';
        card.appendChild(intro);

        const items = [
            ['bi-phone-fill', 'Mobile', CONTACT.mobile, CONTACT.mobileHref],
            ['bi-telephone-fill', 'Telephone', CONTACT.telephone, CONTACT.telephoneHref],
            ['bi-envelope-fill', 'Email', CONTACT.email, CONTACT.emailHref],
            ['bi-globe', 'Website', CONTACT.website, CONTACT.websiteHref],
            ['bi-facebook', 'Facebook', CONTACT.facebook, CONTACT.facebookHref]
        ];

        const list = document.createElement('div');
        list.className = 'marklm-contact-list';

        items.forEach(([iconName, label, value, href]) => {
            const link = document.createElement('a');
            link.className = 'marklm-contact-link';
            link.href = href;
            if (href.startsWith('https://')) {
                link.target = '_blank';
                link.rel = 'noopener noreferrer';
            }

            const icon = document.createElement('i');
            icon.className = `bi ${iconName}`;

            const details = document.createElement('span');
            details.className = 'marklm-contact-details';

            const small = document.createElement('small');
            small.textContent = label;
            const strong = document.createElement('strong');
            strong.textContent = value;

            details.append(small, strong);
            link.append(icon, details);
            list.appendChild(link);
        });

        card.appendChild(list);

        const location = document.createElement('div');
        location.className = 'marklm-contact-location';
        const locationIcon = document.createElement('i');
        locationIcon.className = 'bi bi-geo-alt-fill';
        const locationText = document.createElement('span');
        locationText.textContent = CONTACT.location;
        location.append(locationIcon, locationText);
        card.appendChild(location);

        messages.appendChild(card);
        scrollMessages();
    }

    function addBotFallback(message) {
        addMessage(message, 'bot');
        addContactCard();
    }

    function showTyping() {
        const row = document.createElement('div');
        row.className = 'marklm-message marklm-bot';
        row.id = 'marklm-typing';

        const avatar = document.createElement('div');
        avatar.className = 'marklm-message-avatar';
        const icon = document.createElement('i');
        icon.className = 'bi bi-robot';
        avatar.appendChild(icon);

        const typing = document.createElement('div');
        typing.className = 'marklm-typing';
        typing.setAttribute('role', 'status');
        typing.setAttribute('aria-label', 'MarkLM is preparing a response');

        for (let i = 0; i < 3; i++) typing.appendChild(document.createElement('span'));
        row.append(avatar, typing);
        messages.appendChild(row);
        scrollMessages();
    }

    function removeTyping() {
        document.getElementById('marklm-typing')?.remove();
    }

    async function sendMessage(rawQuestion) {
        const question = String(rawQuestion || '').trim();
        if (!question || isSending) return;

        isSending = true;
        input.disabled = true;
        sendButton.disabled = true;
        form.setAttribute('aria-busy', 'true');

        addMessage(question, 'user');
        input.value = '';
        showTyping();

        const controller = new AbortController();
        const timeoutId = window.setTimeout(() => controller.abort(), 45000);

        try {
            const response = await fetch(MARKLM_API_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: question }),
                signal: controller.signal
            });

            let result;
            try {
                result = await response.json();
            } catch {
                throw new Error('The server returned an invalid response.');
            }

            if (!response.ok) {
                throw new Error(result.error || `Request failed (${response.status}).`);
            }

            removeTyping();

            const answer = typeof result.answer === 'string' ? result.answer.trim() : '';
            const reliable = result.success === true &&
                result.matched !== false &&
                answer.length > 0;

            if (reliable) {
                addMessage(answer, 'bot');
            } else {
                addBotFallback(
                    answer || 'I could not find a reliable answer to that question in my current knowledge base.'
                );
            }
        } catch (error) {
            removeTyping();
            console.error('MarkLM API error:', error);

            const message = error.name === 'AbortError'
                ? 'The assistant is taking longer than expected and the request timed out.'
                : 'I cannot connect to the AI assistant right now. You can still reach Kuya Mark Wi-Fi directly using the contact details below.';

            addBotFallback(message);
        } finally {
            window.clearTimeout(timeoutId);
            isSending = false;
            input.disabled = false;
            sendButton.disabled = false;
            form.removeAttribute('aria-busy');
            if (!panel.hidden) input.focus();
        }
    }

    form.addEventListener('submit', event => {
        event.preventDefault();
        sendMessage(input.value);
    });

    suggestions?.addEventListener('click', event => {
        const button = event.target.closest('button[data-question]');
        if (!button || !suggestions.contains(button)) return;
        sendMessage(button.dataset.question);
    });
}
