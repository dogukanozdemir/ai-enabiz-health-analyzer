// Content script that runs on e-Nabız pages

// Detect when user is logged in
function detectLogin() {
  // Check if we're on e-Nabız and logged in
  const isLoggedIn = document.querySelector('.ProfilPhotoBox') !== null;
  
  if (isLoggedIn) {
    console.log('User logged in to e-Nabız');
    // Could notify the extension popup
    chrome.runtime.sendMessage({ 
      action: 'userLoggedIn',
      url: window.location.href 
    });
  }
}

// Run on page load
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', detectLogin);
} else {
  detectLogin();
}

// Watch for navigation changes (SPA)
let lastUrl = location.href;
new MutationObserver(() => {
  const url = location.href;
  if (url !== lastUrl) {
    lastUrl = url;
    detectLogin();
  }
}).observe(document, { subtree: true, childList: true });

