import httpx
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
from datetime import datetime
import re
import json
from urllib.parse import unquote


class EnabizScraper:
    """Scraper for e-Nabız health data"""
    
    BASE_URL = "https://enabiz.gov.tr"
    TESTS_URL = f"{BASE_URL}/Home/Tahlillerim"
    IMAGING_URL = f"{BASE_URL}/Home/RadyolojikGoruntulerim"
    
    def __init__(self, session_data: Dict[str, str]):
        """
        Initialize scraper with session data
        
        Args:
            session_data: Dict containing cookies and headers for authentication
        """
        self.session_data = session_data
        self.client = None
    
    def _setup_client(self) -> httpx.AsyncClient:
        """Setup HTTP client with session cookies"""
        cookies_raw = self.session_data.get("cookies", {})
        
        # URL-decode cookies
        cookies = {}
        antiforgery_token = None
        for name, value in cookies_raw.items():
            decoded_value = unquote(value)
            cookies[name] = decoded_value
            print(f"[SCRAPER] Cookie {name}: {decoded_value[:50]}...")
            
            # Extract anti-forgery token for POST requests
            if 'Antiforgery' in name:
                antiforgery_token = decoded_value
                print(f"[SCRAPER] Found anti-forgery token: {antiforgery_token[:30]}...")
        
        # Store antiforgery token for later use
        self.antiforgery_token = antiforgery_token
        
        # Use realistic browser headers that e-Nabız expects
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,tr;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": "https://enabiz.gov.tr/Home/Tahlillerim",
            "Origin": "https://enabiz.gov.tr",
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Ch-Ua": '"Brave";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"macOS"',
            "X-Requested-With": "XMLHttpRequest"  # Mark as AJAX request
        }
        
        # Add anti-forgery token to headers if available
        if antiforgery_token:
            headers["RequestVerificationToken"] = antiforgery_token
        
        return httpx.AsyncClient(
            cookies=cookies,
            headers=headers,
            follow_redirects=True,
            timeout=30.0
        )
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.client = self._setup_client()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.client:
            await self.client.aclose()
    
    async def fetch_user_info(self) -> Dict[str, str]:
        """
        Fetch user profile information from e-Nabız
        
        Returns:
            Dict with tc_kimlik and name
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        try:
            print("[SCRAPER] Fetching user profile info...")
            
            # Try profile page first
            response = await self.client.get(f"{self.BASE_URL}/Home/Index")
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')
                
                # Try to find TC Kimlik and name from various places in the HTML
                tc_kimlik = None
                name = None
                
                # Method 1: Look for TC Kimlik in any text that matches 11 digits
                all_text = soup.get_text()
                tc_matches = re.findall(r'\b(\d{11})\b', all_text)
                if tc_matches:
                    # Take the first 11-digit number found
                    tc_kimlik = tc_matches[0]
                    print(f"[SCRAPER] Found TC Kimlik in page text: {tc_kimlik[:3]}****{tc_kimlik[-2:]}")
                
                # Method 2: Check for TC Kimlik in specific elements
                if not tc_kimlik:
                    user_info_elements = soup.find_all(['div', 'span', 'p', 'a', 'li'])
                    for elem in user_info_elements:
                        text = elem.get_text(strip=True)
                        tc_match = re.search(r'(\d{11}|\d{3}\s*\d{2}\s*\d{3}\s*\d{2})', text)
                        if tc_match:
                            tc_kimlik = tc_match.group(1).replace(' ', '')
                            print(f"[SCRAPER] Found TC Kimlik in element: {tc_kimlik[:3]}****{tc_kimlik[-2:]}")
                            break
                
                # Method 3: Look in scripts and JSON data
                if not tc_kimlik:
                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string:
                            # Try various patterns
                            patterns = [
                                r'["\']tc["\']:\s*["\'](\d{11})["\']',
                                r'tcKimlik["\']?\s*[:=]\s*["\']?(\d{11})',
                                r'kimlikNo["\']?\s*[:=]\s*["\']?(\d{11})',
                                r'"(\d{11})"'
                            ]
                            for pattern in patterns:
                                tc_match = re.search(pattern, script.string, re.I)
                                if tc_match:
                                    tc_kimlik = tc_match.group(1)
                                    print(f"[SCRAPER] Found TC Kimlik in script: {tc_kimlik[:3]}****{tc_kimlik[-2:]}")
                                    break
                            if tc_kimlik:
                                break
                
                # Try to find name - look for common patterns
                # Check for name in header, profile dropdown, or welcome message
                for elem in soup.find_all(['span', 'div', 'a', 'li', 'p']):
                    text = elem.get_text(strip=True)
                    # Look for Turkish greetings like "Hoşgeldiniz NAME" or just capitalized names
                    if any(greeting in text.lower() for greeting in ['hoşgeldin', 'merhaba', 'sayın']):
                        # Extract name after greeting
                        name_match = re.search(r'(?:hoşgeldin|merhaba|sayın)\s+([A-ZĞÜŞİÖÇ][a-zğüşıöç]+(?:\s+[A-ZĞÜŞİÖÇ][a-zğüşıöç]+)*)', text, re.I)
                        if name_match:
                            name = name_match.group(1).strip()
                            print(f"[SCRAPER] Found name: {name}")
                            break
                
                # Fallback: look for capitalized words that might be names
                if not name:
                    name_elements = soup.find_all(['span', 'div', 'a'], class_=re.compile(r'(name|user|profile)', re.I))
                    for elem in name_elements:
                        text = elem.get_text(strip=True)
                        # Look for 2-3 capitalized words (typical Turkish name format)
                        name_match = re.match(r'^([A-ZĞÜŞİÖÇ][a-zğüşıöç]+(?:\s+[A-ZĞÜŞİÖÇ][a-zğüşıöç]+){1,3})$', text)
                        if name_match and len(text) > 5:  # Reasonable name length
                            name = name_match.group(1)
                            print(f"[SCRAPER] Found name in element: {name}")
                            break
                
                print(f"[SCRAPER] User info extraction completed. TC found: {bool(tc_kimlik)}, Name found: {bool(name)}")
                
                return {
                    "tc_kimlik": tc_kimlik or "",
                    "name": name or "Unknown User"
                }
            else:
                print(f"[SCRAPER] Failed to fetch profile: status={response.status_code}")
                return {"tc_kimlik": "", "name": "Unknown User"}
                
        except Exception as e:
            print(f"[SCRAPER] Error fetching user info: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            return {"tc_kimlik": "", "name": "Unknown User"}
    
    def _parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse Turkish date string to datetime"""
        try:
            # Try DD.MM.YYYY format
            return datetime.strptime(date_str.strip(), "%d.%m.%Y")
        except:
            try:
                # Try other formats
                return datetime.strptime(date_str.strip(), "%d/%m/%Y")
            except:
                return None
    
    def _parse_numeric_value(self, value_str: str) -> Optional[float]:
        """Extract numeric value from result string"""
        if not value_str:
            return None
        
        # Remove whitespace
        value_str = value_str.strip()
        
        # Handle special cases like ">1000" or "<0.5"
        value_str = re.sub(r'^[><≥≤]', '', value_str)
        
        # Replace comma with dot for decimal
        value_str = value_str.replace(',', '.')
        
        try:
            return float(value_str)
        except:
            return None
    
    def _parse_reference_range(self, ref_str: str) -> tuple[Optional[float], Optional[float]]:
        """Parse reference range string to min/max values"""
        if not ref_str:
            return None, None
        
        # Handle formats like "70-150", "0-5,61", "4.5 - 11.0"
        ref_str = ref_str.strip().replace(',', '.')
        
        match = re.search(r'([\d.]+)\s*-\s*([\d.]+)', ref_str)
        if match:
            try:
                return float(match.group(1)), float(match.group(2))
            except:
                pass
        
        return None, None
    
    async def fetch_blood_tests(self) -> List[Dict]:
        """
        Fetch and parse blood test data from e-Nabız
        Fetches data for multiple years to get complete history
        
        Returns:
            List of blood test dictionaries
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        all_tests = []
        current_year = datetime.now().year
        print(f"[SCRAPER] fetch_blood_tests started, current_year={current_year}")
        
        # Strategy: Make a single POST request for ALL years at once (2014 to current_year)
        # This mimics what the user would do: select date range and click Search
        start_year = 2014  # Can be made configurable
        end_year = current_year
        
        print(f"[SCRAPER] Fetching blood tests for date range {start_year}-{end_year}")
        
        try:
            post_url = f"{self.BASE_URL}/Tahlil/Index"
            post_data = {
                'baslangicTarihi': str(start_year),
                'bitisTarihi': str(end_year),
                'activeTab': '0'
            }
            print(f"[SCRAPER] POST to {post_url} with data={post_data}")
            
            # Set Content-Type for form data
            headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
            response = await self.client.post(post_url, data=post_data, headers=headers)
            print(f"[SCRAPER] POST response: status={response.status_code}, length={len(response.text)}")
            
            # Save response for debugging
            with open('/tmp/enabiz_post_response.html', 'w', encoding='utf-8') as f:
                f.write(response.text)
            print(f"[SCRAPER] Response saved to /tmp/enabiz_post_response.html")
            
            if response.status_code == 200 and len(response.text) > 1000:
                all_tests = self._parse_blood_tests_html(response.text, None)
                print(f"[SCRAPER] Found {len(all_tests)} tests from POST request")
        except Exception as e:
            print(f"[SCRAPER] Error in POST request: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
        
        # If POST failed or returned no results, try GET as fallback
        if len(all_tests) == 0:
            print(f"[SCRAPER] POST returned no tests, falling back to GET method")
            
            try:
                response = await self.client.get(self.TESTS_URL)
                response.raise_for_status()
                print(f"[SCRAPER] GET response: status={response.status_code}, length={len(response.text)}")
                
                # Save response for debugging
                with open('/tmp/enabiz_get_response.html', 'w', encoding='utf-8') as f:
                    f.write(response.text)
                print(f"[SCRAPER] Response saved to /tmp/enabiz_get_response.html")
                
                all_tests = self._parse_blood_tests_html(response.text, current_year)
            except Exception as e:
                print(f"[SCRAPER] Error in GET fallback: {type(e).__name__}: {e}")
                import traceback
                traceback.print_exc()
        
        print(f"[SCRAPER] fetch_blood_tests completed: total_tests={len(all_tests)}")
        return all_tests
    
    def _parse_blood_tests_html(self, html_content: str, year: int = None) -> List[Dict]:
        """Parse blood tests from HTML content"""
        soup = BeautifulSoup(html_content, 'lxml')
        tests = []
        print(f"[SCRAPER] _parse_blood_tests_html: year={year}, html_length={len(html_content)}")
        
        # Check if we're on login page - be specific to avoid false positives
        # Look for actual login form elements, not just the word "login" in help text
        if soup.find('input', {'id': 'tridField'}) or soup.find('input', {'name': 'password'}):
            print("[SCRAPER] WARNING: Got login page - session may be expired")
            return []
        
        # Find all accordion items (each date group)
        # Note: E-Nabız uses client-side pagination, but ALL items are in the HTML
        # Look for items with display:none as well (pagination hides them)
        accordion_items = soup.find_all('div', class_='accordion-item')
        print(f"[SCRAPER] Found {len(accordion_items)} accordion items in HTML")
        
        for item in accordion_items:
            # Extract date from header
            date_element = item.find('span', class_='zTarihS')
            if not date_element:
                continue
            
            date_str = date_element.text.strip()
            test_date = self._parse_date(date_str)
            if not test_date:
                continue
            
            # Extract hospital name
            hospital_element = item.find('div', class_='hastaneAdi')
            hospital_name = hospital_element.text.strip() if hospital_element else None
            
            # Find all test items in this date group
            test_items = item.find_all('div', class_='tahlilList')
            
            for test_item in test_items:
                try:
                    # Extract test name - look for span or div with id='islemAdi'
                    test_name_elem = test_item.find('span', id='islemAdi')
                    if not test_name_elem:
                        test_name_elem = test_item.find('div', id='islemAdi')
                    if not test_name_elem:
                        # Try finding by attribute islemadi
                        test_name_elem = test_item.find(attrs={'islemadi': True})
                    if not test_name_elem:
                        continue
                    
                    # Get test name from text or islemadi attribute
                    test_name = test_name_elem.get('islemadi', test_name_elem.text.strip()).strip()
                    if not test_name:
                        continue
                    
                    # Determine status from CSS classes in header
                    status = "unknown"
                    header = test_item.find('div', class_='tahlilHeader')
                    if header:
                        if header.find('div', class_='refNormal'):
                            status = "normal"
                        elif header.find('div', class_='refDisi'):
                            status = "out_of_reference"
                    
                    # Extract test details from body
                    test_body = test_item.find('div', class_='tahlilBody')
                    if not test_body:
                        continue
                    
                    columns = test_body.find_all('div', class_='columnContainer')
                    
                    result_value = None
                    result_unit = None
                    reference_range = None
                    
                    for col in columns:
                        text = col.text.strip()
                        if 'Result :' in text or 'Sonuç :' in text:
                            result_value = text.split(':', 1)[1].strip()
                        elif 'Result Unit :' in text or 'Sonuç Birimi :' in text:
                            result_unit = text.split(':', 1)[1].strip()
                        elif 'Reference Value :' in text or 'Referans Değer :' in text or 'Referans Aralığı :' in text:
                            reference_range = text.split(':', 1)[1].strip()
                    
                    # Skip if no result value found
                    if not result_value:
                        continue
                    
                    # Parse numeric values
                    result_numeric = self._parse_numeric_value(result_value) if result_value else None
                    ref_min, ref_max = self._parse_reference_range(reference_range) if reference_range else (None, None)
                    
                    tests.append({
                        'test_date': test_date,
                        'test_name': test_name,
                        'result_value': result_value,
                        'result_value_numeric': result_numeric,
                        'result_unit': result_unit,
                        'reference_range': reference_range,
                        'reference_min': ref_min,
                        'reference_max': ref_max,
                        'status': status,
                        'hospital_name': hospital_name,
                        'raw_data': str(test_item)[:500]  # Store snippet for debugging
                    })
                
                except Exception as e:
                    # Log error but continue processing other tests
                    print(f"Error parsing test item: {e}")
                    import traceback
                    traceback.print_exc()
                    continue
        
        print(f"[SCRAPER] _parse_blood_tests_html completed: year={year}, accordion_items={len(accordion_items)}, tests_parsed={len(tests)}")
        return tests
    
    async def fetch_imaging_reports(self) -> List[Dict]:
        """
        Fetch and parse imaging reports from e-Nabız
        Fetches data for multiple years to get complete history
        
        Returns:
            List of imaging report dictionaries
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        all_reports = []
        current_year = datetime.now().year
        print(f"[SCRAPER] fetch_imaging_reports started, current_year={current_year}")
        
        # Strategy: Make a single POST request for ALL years at once
        start_year = 2014
        end_year = current_year
        
        print(f"[SCRAPER] Fetching imaging reports for date range {start_year}-{end_year}")
        
        try:
            # Correct endpoint and parameters for imaging (different from blood tests!)
            post_url = f"{self.BASE_URL}/RadyolojikGoruntu/Index"
            post_data = {
                'startYear': str(start_year),
                'endYear': str(end_year)
            }
            print(f"[SCRAPER] POST to {post_url} with data={post_data}")
            
            headers = {"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}
            response = await self.client.post(post_url, data=post_data, headers=headers)
            print(f"[SCRAPER] Imaging POST response: status={response.status_code}, length={len(response.text)}")
            
            if response.status_code == 200 and len(response.text) > 1000:
                all_reports = self._parse_imaging_html(response.text)
                print(f"[SCRAPER] Found {len(all_reports)} imaging reports from POST request")
        except Exception as e:
            print(f"[SCRAPER] Error in imaging POST request: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
        
        # Fallback to GET if POST failed or returned no results
        if len(all_reports) == 0:
            print(f"[SCRAPER] POST returned no imaging reports, falling back to GET method")
            try:
                response = await self.client.get(self.IMAGING_URL)
                response.raise_for_status()
                all_reports = self._parse_imaging_html(response.text)
                print(f"[SCRAPER] GET fallback found {len(all_reports)} reports")
            except Exception as e:
                print(f"[SCRAPER] Error in imaging GET fallback: {type(e).__name__}: {e}")
                import traceback
                traceback.print_exc()
        
        # Fetch detailed report text for each report that has an order_id
        print(f"[SCRAPER] Fetching detailed report text for {len(all_reports)} reports...")
        for i, report in enumerate(all_reports):
            if report.get('order_id'):
                try:
                    report_text = await self.fetch_report_detail(report['order_id'])
                    if report_text:
                        report['report_text'] = report_text
                        report['findings'] = report_text  # Also store in findings field
                        print(f"[SCRAPER] [{i+1}/{len(all_reports)}] Fetched report text ({len(report_text)} chars)")
                    else:
                        print(f"[SCRAPER] [{i+1}/{len(all_reports)}] No report text available")
                except Exception as e:
                    print(f"[SCRAPER] [{i+1}/{len(all_reports)}] Error fetching report text: {e}")
                    continue
            else:
                print(f"[SCRAPER] [{i+1}/{len(all_reports)}] No order_id, skipping report fetch")
        
        print(f"[SCRAPER] fetch_imaging_reports completed: total_reports={len(all_reports)}")
        return all_reports
    
    def _parse_imaging_html(self, html_content: str) -> List[Dict]:
        """Parse imaging reports from HTML content"""
        soup = BeautifulSoup(html_content, 'lxml')
        reports = []
        
        # Find all radiology cards
        cards = soup.find_all('div', class_='card radyolojiCardListe')
        print(f"[SCRAPER] Found {len(cards)} imaging report cards")
        
        for card in cards:
            try:
                # Extract hospital name
                hospital_elem = card.find('div', class_='RhastaneAdi')
                hospital_name = hospital_elem.text.strip() if hospital_elem else None
                
                # Extract date
                date_elem = card.find('div', class_='Rtarih')
                date_str = None
                if date_elem:
                    date_span = date_elem.find('span')
                    if date_span:
                        date_str = date_span.text.strip()
                
                report_date = self._parse_date(date_str) if date_str else None
                if not report_date:
                    continue
                
                # Extract description
                desc_elem = card.find('div', class_='Raciklama')
                description = None
                if desc_elem:
                    desc_text = desc_elem.text.strip()
                    # Remove "Explanation :" prefix
                    if ':' in desc_text:
                        description = desc_text.split(':', 1)[1].strip()
                    else:
                        description = desc_text
                
                # Try to extract imaging type and body part
                imaging_type = None
                body_part = None
                if description:
                    # Simple heuristics
                    desc_upper = description.upper()
                    if 'MR' in desc_upper or 'MRI' in desc_upper:
                        imaging_type = 'MR'
                    elif 'CT' in desc_upper or 'BT' in desc_upper:
                        imaging_type = 'CT'
                    elif 'US' in desc_upper or 'USG' in desc_upper or 'ULTRASON' in desc_upper:
                        imaging_type = 'Ultrasound'
                    elif 'GRAFİ' in desc_upper or 'X-RAY' in desc_upper or 'RÖNTGEN' in desc_upper:
                        imaging_type = 'X-Ray'
                    
                    # Extract body part (this is simplified)
                    body_part = description
                
                # Check if report is available and extract order ID
                report_btn = card.find('a', class_='siyahBtn')
                has_report = report_btn is not None
                order_id = None
                
                if report_btn and 'onclick' in report_btn.attrs:
                    # Extract order ID from onclick="GetRaporHtml('ENCRYPTED_ID')"
                    onclick_str = report_btn['onclick']
                    import re
                    match = re.search(r"GetRaporHtml\('([^']+)'\)", onclick_str)
                    if match:
                        order_id = match.group(1)
                        # URL decode the order ID (it's HTML entity encoded)
                        import html
                        order_id = html.unescape(order_id)
                        print(f"[SCRAPER] Found order_id for report: {order_id[:30]}...")
                
                # Check if images are available
                image_link = card.find('a', string=lambda text: 'Radiological Images' in text if text else False)
                has_images = image_link is not None
                
                reports.append({
                    'report_date': report_date,
                    'hospital_name': hospital_name,
                    'imaging_type': imaging_type,
                    'body_part': body_part,
                    'description': description,
                    'image_available': 1 if has_images else 0,
                    'order_id': order_id,  # Store for fetching detailed report
                    'raw_data': str(card)[:500]
                })
            
            except Exception as e:
                print(f"Error parsing imaging report: {e}")
                continue
        
        return reports
    
    async def fetch_report_detail(self, order_id: str) -> Optional[str]:
        """
        Fetch detailed report text for an imaging report
        
        Args:
            order_id: The encrypted order ID from e-Nabız
            
        Returns:
            Report HTML text or None
        """
        if not self.client:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        if not order_id:
            return None
        
        try:
            print(f"[SCRAPER] Fetching detailed report for order_id: {order_id[:30]}...")
            
            # Call the same endpoint the browser uses
            response = await self.client.get(
                f"{self.BASE_URL}/RadyolojikGoruntu/GetRaporByOrder",
                params={"orderId": order_id}
            )
            
            if response.status_code == 200:
                try:
                    # Response is JSON with 'rapor' field containing HTML
                    data = response.json()
                    report_html = data.get('rapor', '')
                    
                    if report_html and report_html.strip():
                        # Clean up HTML to extract text
                        soup = BeautifulSoup(report_html, 'lxml')
                        report_text = soup.get_text(separator='\n', strip=True)
                        print(f"[SCRAPER] Fetched report text: {len(report_text)} characters")
                        return report_text
                    else:
                        print(f"[SCRAPER] No report content available for this order (empty rapor field)")
                        return None
                except json.JSONDecodeError as e:
                    # Try to see what we actually got
                    print(f"[SCRAPER] Failed to parse report JSON response: {e}")
                    print(f"[SCRAPER] Response content type: {response.headers.get('content-type')}")
                    print(f"[SCRAPER] Response first 200 chars: {response.text[:200]}")
                    
                    # If it's HTML directly (not JSON), try to parse it
                    if 'html' in response.headers.get('content-type', '').lower() or response.text.strip().startswith('<'):
                        print(f"[SCRAPER] Response appears to be HTML, parsing directly...")
                        soup = BeautifulSoup(response.text, 'lxml')
                        report_text = soup.get_text(separator='\n', strip=True)
                        if len(report_text) > 100:  # Has meaningful content
                            print(f"[SCRAPER] Successfully parsed HTML report: {len(report_text)} characters")
                            return report_text
                    
                    return None
                except Exception as e:
                    print(f"[SCRAPER] Unexpected error parsing report: {type(e).__name__}: {e}")
                    return None
            else:
                print(f"[SCRAPER] Failed to fetch report: status={response.status_code}")
                return None
                
        except Exception as e:
            print(f"[SCRAPER] Error fetching report detail: {type(e).__name__}: {e}")
            return None


async def test_scraper():
    """Test function for the scraper"""
    # Example session data structure
    session_data = {
        "cookies": {
            ".AspNetCore.Session": "your-session-cookie",
            # Add other cookies as needed
        },
        "headers": {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
        }
    }
    
    async with EnabizScraper(session_data) as scraper:
        tests = await scraper.fetch_blood_tests()
        print(f"Fetched {len(tests)} blood tests")
        
        reports = await scraper.fetch_imaging_reports()
        print(f"Fetched {len(reports)} imaging reports")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_scraper())

