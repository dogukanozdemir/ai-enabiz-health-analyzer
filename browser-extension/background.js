// Background service worker for the extension

chrome.runtime.onInstalled.addListener(() => {
  console.log('E-Nabız Session Capturer installed');
});

// Listen for messages from content script
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'captureSession') {
    // Handle session capture requests
    sendResponse({ status: 'received' });
  }
});

