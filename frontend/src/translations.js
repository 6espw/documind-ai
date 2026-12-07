export const translations = {
  en: {
    subtitle: 'Answers you can check, page by page',
    modes: {
      ai: 'AI mode',
      mixed: 'Partial AI mode',
      offline: 'Offline demonstration',
    },
    offlineDetails: 'Word matching, no AI',
    noLlm: 'No LLM',
    keywordSearch: 'Word matching',
    externalLabel: 'external',
    externalNotice: 'Questions and document text are sent to an external AI provider.',
    localNotice: 'The app is set to process text on this computer.',
    geminiNotice:
      'Gemini Free Tier sends document text to Google. Do not upload personal, sensitive or confidential files.',
    openSidebar: 'Open documents and conversations',
    closeSidebar: 'Close documents and conversations',
    lightMode: 'Switch to light mode',
    darkMode: 'Switch to dark mode',
    changeLanguage: 'Αλλαγή σε ελληνικά',
    documents: 'Documents',
    upload: 'Upload PDFs',
    uploadHint: 'Drop files here or click to browse',
    stages: {
      waiting: 'Waiting…',
      indexing: 'Reading and indexing…',
      overview: 'Creating overview…',
      failed: 'Upload failed',
    },
    noDocuments: 'Upload a PDF to get started.',
    selectAll: 'Select all',
    selected: 'selected',
    pages: 'pages',
    removed: 'suspicious passages removed',
    reindex: 'Reindex',
    needsReindex: 'The embedding model has changed.',
    deleteDocument: 'Delete document',
    confirmDeleteDocument:
      'Delete this document? Excerpts already saved in conversations will remain.',
    overview: 'Document overview',
    overviewReady: 'overview ready',
    showOverview: 'Show overview',
    closeOverview: 'Close overview',
    createOverview: 'Create overview',
    translateOverview: 'Create again in English',
    noOverview: 'Create a short summary, key points and suggested questions.',
    overviewNeedsAi:
      'Overviews need an AI provider. The offline demonstration can only find matching sentences.',
    partialOverview:
      'This is a long document, so the overview uses a selection of text from across it.',
    summary: 'Summary',
    keyPoints: 'Key points',
    suggestedQuestions: 'Suggested questions',
    genericQuestions: [
      'What is this document about?',
      'What are the most important points?',
      'What obligations does it describe?',
      'Are there any important dates or limits?',
    ],
    conversations: 'Conversations',
    newConversation: 'New conversation',
    noConversations: 'Your conversations will appear here.',
    deleteConversation: 'Delete conversation',
    confirmDeleteConversation: 'Delete this conversation?',
    welcomeStart: 'Ask your PDFs.',
    welcomeEnd: 'See where each answer comes from.',
    welcomeText:
      'Ask in English or Greek, then open the sources to check the page behind each answer.',
    searchScope: (selected, total) => `Searching ${selected} of ${total} PDFs`,
    steps: [
      { title: 'Add your PDFs', text: 'Drop them in the sidebar, then choose which to search.' },
      { title: 'Ask a question', text: 'Use your own words, in English or Greek.' },
      { title: 'Check the page', text: 'Click a citation number to see the source text.' },
    ],
    offlineExplanation:
      'This mode finds sentences with matching words. It cannot summarise, translate or understand a question. Set up an AI provider to use those features.',
    question: 'Your question',
    questionPlaceholder: 'Ask about the selected documents…',
    send: 'Send',
    thinking: 'Working on your answer…',
    selectDocument: 'Select at least one document to ask a question.',
    checkAnswers: 'Check the sources before relying on important information.',
    insufficient: 'Not enough evidence',
    offlineWarning: 'This is the closest matching text. It may not answer your question.',
    notes: {
      partial_answer: 'The documents only answer part of this question.',
      partial_context:
        'There was too much text to read in full, so this answer uses a selection of it.',
      unverified_removed:
        'Some text was removed because its quote could not be found in the cited source.',
    },
    sources: 'Sources',
    showSource: 'Show source',
    verifiedQuote: 'Quote found on this page',
    excerpt: 'Excerpt',
    page: 'page',
    openPdf: 'Open PDF',
    documentDeleted: 'Document deleted',
    dismiss: 'Dismiss',
    errors: {
      network: 'Cannot reach DocuMind. Check that the app is still running.',
      free_tier_daily:
        'The daily Gemini limit has been reached. Gemini requests are paused until midnight Pacific time.',
      free_tier_minute:
        'A Gemini limit has been reached. Requests are paused for one minute. If this happens again, check your limits in Google AI Studio.',
      free_tier_unavailable:
        'Google has not allowed this project to use Gemini. Check its status in Google AI Studio. Do not turn on billing if you want to stay on the free tier.',
      provider_auth: 'The AI provider rejected the API key. Check the key in backend/.env.',
      provider_model:
        'The AI model or API address was not found. Check both in backend/.env.',
      provider_quota:
        'Your AI provider account has no available credit. Check its billing page.',
      provider_rate_limit: 'The AI provider is receiving too many requests. Try again soon.',
      provider_timeout: 'The AI provider took too long to reply. Please try again.',
      provider_unreachable:
        'Cannot connect to the AI provider. Check your connection and the API address.',
      provider_unavailable: 'The AI provider is temporarily unavailable. Try again soon.',
      provider_request:
        'The AI provider rejected the request. Check the settings in backend/.env and that the model supports JSON schemas.',
      provider_response: 'The AI provider returned an incomplete answer. Please try again.',
      processing_failed: 'Something went wrong. Check the backend terminal and try again.',
    },
  },
  el: {
    subtitle: 'Απαντήσεις που ελέγχονται σελίδα προς σελίδα',
    modes: {
      ai: 'Λειτουργία AI',
      mixed: 'Μερική λειτουργία AI',
      offline: 'Επίδειξη εκτός σύνδεσης',
    },
    offlineDetails: 'Αντιστοίχιση λέξεων, χωρίς AI',
    noLlm: 'Χωρίς LLM',
    keywordSearch: 'Αντιστοίχιση λέξεων',
    externalLabel: 'εξωτερικό',
    externalNotice:
      'Οι ερωτήσεις και το κείμενο των εγγράφων στέλνονται σε εξωτερικό πάροχο AI.',
    localNotice:
      'Η εφαρμογή έχει ρυθμιστεί να επεξεργάζεται το κείμενο σε αυτόν τον υπολογιστή.',
    geminiNotice:
      'Το δωρεάν Gemini στέλνει το κείμενο των εγγράφων στην Google. Μην ανεβάζετε προσωπικά, ευαίσθητα ή εμπιστευτικά αρχεία.',
    openSidebar: 'Άνοιγμα εγγράφων και συνομιλιών',
    closeSidebar: 'Κλείσιμο εγγράφων και συνομιλιών',
    lightMode: 'Αλλαγή σε φωτεινό θέμα',
    darkMode: 'Αλλαγή σε σκούρο θέμα',
    changeLanguage: 'Switch to English',
    documents: 'Έγγραφα',
    upload: 'Μεταφόρτωση PDF',
    uploadHint: 'Σύρετε αρχεία εδώ ή κάντε κλικ για επιλογή',
    stages: {
      waiting: 'Σε αναμονή…',
      indexing: 'Ανάγνωση και ευρετηρίαση…',
      overview: 'Δημιουργία επισκόπησης…',
      failed: 'Η μεταφόρτωση απέτυχε',
    },
    noDocuments: 'Ανεβάστε ένα PDF για να ξεκινήσετε.',
    selectAll: 'Επιλογή όλων',
    selected: 'επιλεγμένα',
    pages: 'σελίδες',
    removed: 'ύποπτα αποσπάσματα αφαιρέθηκαν',
    reindex: 'Νέα ευρετηρίαση',
    needsReindex: 'Το μοντέλο embeddings έχει αλλάξει.',
    deleteDocument: 'Διαγραφή εγγράφου',
    confirmDeleteDocument:
      'Να διαγραφεί το έγγραφο; Τα αποσπάσματα στις αποθηκευμένες συνομιλίες θα παραμείνουν.',
    overview: 'Επισκόπηση εγγράφου',
    overviewReady: 'έτοιμη επισκόπηση',
    showOverview: 'Εμφάνιση επισκόπησης',
    closeOverview: 'Κλείσιμο επισκόπησης',
    createOverview: 'Δημιουργία επισκόπησης',
    translateOverview: 'Δημιουργία ξανά στα ελληνικά',
    noOverview: 'Δημιουργήστε σύντομη περίληψη, βασικά σημεία και προτεινόμενες ερωτήσεις.',
    overviewNeedsAi:
      'Για την επισκόπηση χρειάζεται πάροχος AI. Η επίδειξη εκτός σύνδεσης βρίσκει μόνο σχετικές προτάσεις.',
    partialOverview:
      'Το έγγραφο είναι μεγάλο, οπότε η επισκόπηση βασίζεται σε επιλεγμένα τμήματα από όλη την έκτασή του.',
    summary: 'Περίληψη',
    keyPoints: 'Βασικά σημεία',
    suggestedQuestions: 'Προτεινόμενες ερωτήσεις',
    genericQuestions: [
      'Με τι έχει να κάνει αυτό το αρχείο;',
      'Ποια είναι τα σημαντικότερα σημεία;',
      'Τι υποχρεώσεις έχω σύμφωνα με το έγγραφο;',
      'Υπάρχουν σημαντικές ημερομηνίες ή όρια;',
    ],
    conversations: 'Συνομιλίες',
    newConversation: 'Νέα συνομιλία',
    noConversations: 'Οι συνομιλίες σας θα εμφανίζονται εδώ.',
    deleteConversation: 'Διαγραφή συνομιλίας',
    confirmDeleteConversation: 'Να διαγραφεί η συνομιλία;',
    welcomeStart: 'Ρωτήστε τα PDF σας.',
    welcomeEnd: 'Δείτε την πηγή κάθε απάντησης.',
    welcomeText:
      'Ρωτήστε στα ελληνικά ή στα αγγλικά και ανοίξτε τις πηγές για να ελέγξετε τη σελίδα πίσω από κάθε απάντηση.',
    searchScope: (selected, total) => `Αναζήτηση σε ${selected} από ${total} PDF`,
    steps: [
      { title: 'Προσθέστε PDF', text: 'Σύρετέ τα στην πλαϊνή στήλη και επιλέξτε πού θα γίνει αναζήτηση.' },
      { title: 'Κάντε μια ερώτηση', text: 'Ρωτήστε με δικά σας λόγια, στα ελληνικά ή στα αγγλικά.' },
      { title: 'Ελέγξτε τη σελίδα', text: 'Πατήστε τον αριθμό μιας παραπομπής για να δείτε το κείμενο της πηγής.' },
    ],
    offlineExplanation:
      'Αυτή η λειτουργία βρίσκει προτάσεις με κοινές λέξεις. Δεν μπορεί να κάνει περιλήψεις, να μεταφράσει ή να κατανοήσει μια ερώτηση. Για αυτές τις δυνατότητες ρυθμίστε έναν πάροχο AI.',
    question: 'Η ερώτησή σας',
    questionPlaceholder: 'Ρωτήστε για τα επιλεγμένα έγγραφα…',
    send: 'Αποστολή',
    thinking: 'Ετοιμάζεται η απάντηση…',
    selectDocument: 'Επιλέξτε τουλάχιστον ένα έγγραφο για να κάνετε ερώτηση.',
    checkAnswers: 'Ελέγξτε τις πηγές πριν βασιστείτε σε σημαντικές πληροφορίες.',
    insufficient: 'Ανεπαρκή στοιχεία',
    offlineWarning:
      'Αυτό είναι το πιο σχετικό κείμενο. Μπορεί να μην απαντά στην ερώτησή σας.',
    notes: {
      partial_answer: 'Τα έγγραφα απαντούν μόνο σε ένα μέρος της ερώτησης.',
      partial_context:
        'Το κείμενο ήταν πολύ μεγάλο, οπότε η απάντηση βασίζεται σε επιλεγμένα τμήματά του.',
      unverified_removed:
        'Αφαιρέθηκε κείμενο επειδή το απόσπασμά του δεν βρέθηκε στην πηγή που αναφέρθηκε.',
    },
    sources: 'Πηγές',
    showSource: 'Εμφάνιση πηγής',
    verifiedQuote: 'Το απόσπασμα βρέθηκε σε αυτή τη σελίδα',
    excerpt: 'Κείμενο πηγής',
    page: 'σελίδα',
    openPdf: 'Άνοιγμα PDF',
    documentDeleted: 'Το έγγραφο διαγράφηκε',
    dismiss: 'Κλείσιμο',
    errors: {
      network: 'Δεν υπάρχει σύνδεση με το DocuMind. Ελέγξτε ότι η εφαρμογή εκτελείται.',
      free_tier_daily:
        'Συμπληρώθηκε το ημερήσιο όριο του Gemini. Τα αιτήματα σταματούν μέχρι τα μεσάνυχτα (ώρα Ειρηνικού).',
      free_tier_minute:
        'Συμπληρώθηκε ένα όριο του Gemini. Τα αιτήματα σταματούν για ένα λεπτό. Αν συμβεί ξανά, ελέγξτε τα όριά σας στο Google AI Studio.',
      free_tier_unavailable:
        'Η Google δεν επιτρέπει σε αυτό το έργο να χρησιμοποιήσει το Gemini. Ελέγξτε την κατάστασή του στο Google AI Studio. Για να παραμείνετε στη δωρεάν χρήση, μην ενεργοποιήσετε χρεώσεις.',
      provider_auth:
        'Ο πάροχος AI απέρριψε το κλειδί API. Ελέγξτε το κλειδί στο backend/.env.',
      provider_model:
        'Δεν βρέθηκε το μοντέλο AI ή η διεύθυνση API. Ελέγξτε τα στο backend/.env.',
      provider_quota:
        'Δεν υπάρχει διαθέσιμο υπόλοιπο στον πάροχο AI. Ελέγξτε τη σελίδα χρεώσεων.',
      provider_rate_limit: 'Ο πάροχος AI δέχεται πολλά αιτήματα. Δοκιμάστε ξανά σε λίγο.',
      provider_timeout: 'Ο πάροχος AI άργησε να απαντήσει. Δοκιμάστε ξανά.',
      provider_unreachable:
        'Δεν υπάρχει σύνδεση με τον πάροχο AI. Ελέγξτε τη σύνδεση και τη διεύθυνση API.',
      provider_unavailable:
        'Ο πάροχος AI δεν είναι προσωρινά διαθέσιμος. Δοκιμάστε ξανά σε λίγο.',
      provider_request:
        'Ο πάροχος AI απέρριψε το αίτημα. Ελέγξτε τις ρυθμίσεις στο backend/.env και ότι το μοντέλο υποστηρίζει JSON schemas.',
      provider_response: 'Ο πάροχος AI έδωσε ελλιπή απάντηση. Δοκιμάστε ξανά.',
      processing_failed: 'Κάτι πήγε στραβά. Ελέγξτε το τερματικό και δοκιμάστε ξανά.',
      // The backend returns these messages in English.
      'This document has already been uploaded.': 'Αυτό το έγγραφο έχει ήδη ανέβει.',
      'Only PDF files are supported.': 'Υποστηρίζονται μόνο αρχεία PDF.',
      'The file is not a valid PDF.': 'Το αρχείο δεν είναι έγκυρο PDF.',
      'The file is too large.': 'Το αρχείο είναι πολύ μεγάλο.',
      'The PDF is damaged or cannot be read.':
        'Το PDF είναι κατεστραμμένο ή δεν μπορεί να διαβαστεί.',
      'Password-protected PDFs are not supported.':
        'Δεν υποστηρίζονται PDF με κωδικό πρόσβασης.',
      'No text was found. Scanned PDFs need OCR before uploading.':
        'Δεν βρέθηκε κείμενο. Τα σαρωμένα PDF χρειάζονται OCR πριν από τη μεταφόρτωση.',
    },
  },
}
