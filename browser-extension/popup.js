let capturedSession = null;

const statusDiv = document.getElementById('status');
const captureBtn = document.getElementById('captureBtn');
const sendBtn = document.getElementById('sendBtn');

function updateStatus(message, type = 'info') {
  statusDiv.textContent = message;
  statusDiv.className = `status ${type}`;
}

async function captureSession() {
  try {
    updateStatus('Capturing session...', 'info');
    
    // Get current tab to check URL
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const currentUrl = tabs[0]?.url || 'https://enabiz.gov.tr';
    console.log('Current tab URL:', currentUrl);
    
    // Method 1: Get ALL cookies (no filter) - then filter manually
    let allCookiesNoFilter = await chrome.cookies.getAll({});
    console.log('Method 1 (all cookies, no filter):', allCookiesNoFilter.length, 'cookies');
    const enabizCookiesFromAll = allCookiesNoFilter.filter(c => 
      c.domain.includes('enabiz') || c.name.includes('Enabiz') || c.name.includes('SAGLIK')
    );
    console.log('  - Filtered for enabiz:', enabizCookiesFromAll.length, 'cookies');
    enabizCookiesFromAll.forEach(c => console.log(`    ${c.name} (${c.domain})`));
    
    // Method 2: Get cookies using current tab URL
    let cookies = await chrome.cookies.getAll({
      url: currentUrl
    });
    console.log('Method 2 (current URL):', cookies.length, 'cookies');
    
    // Method 3: Try specific URL
    const urlCookies = await chrome.cookies.getAll({
      url: 'https://enabiz.gov.tr'
    });
    console.log('Method 3 (https://enabiz.gov.tr):', urlCookies.length, 'cookies');
    
    // Method 4: Try with path
    const pathCookies = await chrome.cookies.getAll({
      url: 'https://enabiz.gov.tr/Home/Tahlillerim'
    });
    console.log('Method 4 (with path):', pathCookies.length, 'cookies');
    
    // Method 5: Domain-based
    const domainCookies1 = await chrome.cookies.getAll({
      domain: 'enabiz.gov.tr'
    });
    console.log('Method 5 (domain enabiz.gov.tr):', domainCookies1.length, 'cookies');
    
    const domainCookies2 = await chrome.cookies.getAll({
      domain: '.enabiz.gov.tr'
    });
    console.log('Method 6 (domain .enabiz.gov.tr):', domainCookies2.length, 'cookies');
    
    // Merge all cookies and remove duplicates
    const allCookies = [
      ...enabizCookiesFromAll, 
      ...cookies, 
      ...urlCookies, 
      ...pathCookies, 
      ...domainCookies1, 
      ...domainCookies2
    ];
    cookies = Array.from(
      new Map(allCookies.map(c => [c.name + c.domain, c])).values()
    );
    
    console.log('Total unique cookies after merge:', cookies.length);
    console.log('All cookie names:', cookies.map(c => `${c.name} (${c.domain})`).join(', '));
    
    if (cookies.length === 0) {
      updateStatus('No cookies found. Please make sure you are logged in to e-Nabız and on the enabiz.gov.tr domain.', 'error');
      return;
    }
    
    // Log all cookies for debugging
    console.log('Found cookies:', cookies.map(c => ({ name: c.name, domain: c.domain })));
    
    // Find the session cookie - e-Nabız uses .EnabizSESSIONID
    let sessionCookie = cookies.find(c => c.name === '.EnabizSESSIONID');
    
    // Try alternative names if not found
    if (!sessionCookie) {
      sessionCookie = cookies.find(c => c.name === 'EnabizSESSIONID');
    }
    
    if (!sessionCookie) {
      sessionCookie = cookies.find(c => c.name === '.AspNetCore.Session');
    }
    
    if (!sessionCookie) {
      sessionCookie = cookies.find(c => c.name.includes('SESSIONID'));
    }
    
    if (!sessionCookie) {
      sessionCookie = cookies.find(c => c.name.toLowerCase().includes('session'));
    }
    
    const antiforgeryCookie = cookies.find(c => c.name === '.AspNetCore.Antiforgery' || c.name.includes('Antiforgery'));
    
    if (!sessionCookie) {
      // Show what cookies we found to help debug
      const cookieNames = cookies.map(c => c.name).join(', ');
      updateStatus(`Session cookie not found. Found these cookies: ${cookieNames}. Please login to e-Nabız first.`, 'error');
      console.log('Available cookies:', cookies);
      return;
    }
    
    // Build session data - include all relevant cookies
    capturedSession = {
      cookies: {},
      headers: {
        'User-Agent': navigator.userAgent
      }
    };
    
    // Add the session cookie with its actual name
    capturedSession.cookies[sessionCookie.name] = sessionCookie.value;
    
    // Add antiforgery if found
    if (antiforgeryCookie) {
      capturedSession.cookies[antiforgeryCookie.name] = antiforgeryCookie.value;
    }
    
    // Add any other important cookies
    cookies.forEach(cookie => {
      // Include AspNetCore cookies
      if (cookie.name.includes('AspNetCore') && !capturedSession.cookies[cookie.name]) {
        capturedSession.cookies[cookie.name] = cookie.value;
      }
      // Include SAGLIK cookies (health-related)
      if (cookie.name.includes('SAGLIK') && !capturedSession.cookies[cookie.name]) {
        capturedSession.cookies[cookie.name] = cookie.value;
      }
      // Include any other SESSIONID variants
      if (cookie.name.includes('SESSIONID') && !capturedSession.cookies[cookie.name]) {
        capturedSession.cookies[cookie.name] = cookie.value;
      }
    });
    
    // Also send the User-Agent that was used when capturing
    capturedSession.headers = {
      "User-Agent": navigator.userAgent
    };
    
    console.log('Captured session data:', {
      cookieCount: Object.keys(capturedSession.cookies).length,
      cookieNames: Object.keys(capturedSession.cookies)
    });
    
    updateStatus('✓ Session captured successfully! Found ' + Object.keys(capturedSession.cookies).length + ' cookies.', 'success');
    sendBtn.disabled = false;
    
  } catch (error) {
    updateStatus(`Error: ${error.message}`, 'error');
  }
}

async function sendToApp() {
  if (!capturedSession) {
    updateStatus('No session to send. Capture first.', 'error');
    return;
  }
  
  try {
    updateStatus('Sending to Health Analyzer...', 'info');
    
    const response = await fetch('http://localhost:8000/api/session/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        session_data: capturedSession
      })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    
    const data = await response.json();
    updateStatus('✓ Session saved! Syncing data...', 'success');
    
    // Trigger data sync
    setTimeout(async () => {
      try {
        const syncResponse = await fetch('http://localhost:8000/api/data/sync');
        if (syncResponse.ok) {
          const syncData = await syncResponse.json();
          
          // Show user info if available
          let statusMessage = `✓ Complete! `;
          if (syncData.user_name) {
            statusMessage += `Synced data for ${syncData.user_name}. `;
          }
          statusMessage += `Added ${syncData.blood_tests_added} tests, ${syncData.imaging_reports_added} reports`;
          
          updateStatus(statusMessage, 'success');
          
          // Show user info in a separate div if available
          if (syncData.user_name && syncData.user_id) {
            const userInfoDiv = document.getElementById('userInfo');
            if (userInfoDiv) {
              userInfoDiv.innerHTML = `
                <div style="margin-top: 10px; padding: 10px; background: #e7f3ff; border-radius: 4px; border: 1px solid #2196F3;">
                  <strong>👤 Detected User:</strong><br/>
                  ${syncData.user_name}<br/>
                  <small>User ID: ${syncData.user_id}</small>
                </div>
              `;
              userInfoDiv.style.display = 'block';
            }
          }
        }
      } catch (err) {
        updateStatus('✓ Session saved! Please sync manually.', 'success');
      }
    }, 1000);
    
  } catch (error) {
    updateStatus(`Error sending: ${error.message}`, 'error');
  }
}

captureBtn.addEventListener('click', captureSession);
sendBtn.addEventListener('click', sendToApp);

