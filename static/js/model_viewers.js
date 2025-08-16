export function renderFlashCardViewer(flashCardSet) {
    return `
        <div class="flash-card-viewer">
            <pre style="background:#f3f3f3; padding:1em; border-radius:8px; color:#333;">${JSON.stringify(flashCardSet, null, 2)}</pre>
        </div>
    `;
}

export function renderQuizViewer(quiz) {
    return `<div class="quiz-viewer"><pre style="background:#f3f3f3; padding:1em; border-radius:8px; color:#333;">${JSON.stringify(quiz, null, 2)}</pre></div>`;
}

export function renderSummaryViewer(summary) {
    return `<div class="summary-viewer"><pre style="background:#f3f3f3; padding:1em; border-radius:8px; color:#333;">${JSON.stringify(summary, null, 2)}</pre></div>`;
} 