import 'package:flutter/widgets.dart';

/// App text in the farmer's language. The English text is the key, so untranslated text (and text
/// from the server) simply shows in English. MaterialApp.locale follows the language picker.
/// shortcut: Tamil only; for another language add a map below and its code in main.dart.
extension Tr on BuildContext {
  String tr(String english, [Map<String, Object?> args = const {}]) {
    final map = _maps[Localizations.maybeLocaleOf(this)?.languageCode];
    var s = map?[english] ?? english;
    args.forEach((k, v) => s = s.replaceAll('{$k}', '$v'));
    return s;
  }
}

const translatedLanguages = ['en', 'ta'];

const _maps = {'ta': _ta};

const _ta = <String, String>{
  // home, tabs, connection
  'Farmer': 'விவசாயி',
  'My scans': 'ஸ்கேன்கள்',
  'Ask AI': 'AI கேள்',
  'Weather': 'வானிலை',
  'IoT': 'சென்சார்',
  'Scan leaf': 'இலை ஸ்கேன்',
  'Sign out': 'வெளியேறு',
  'Checking…': 'சரிபார்க்கிறது…',
  'Not checked': 'சரிபார்க்கவில்லை',
  'Server unreachable': 'சர்வரை அடைய முடியவில்லை',
  'No model loaded': 'AI மாடல் ஏற்றப்படவில்லை',
  'Partial: disease only': 'பகுதி: நோய் மாடல் மட்டும்',
  'Partial: pest only': 'பகுதி: பூச்சி மாடல் மட்டும்',
  'AI ready': 'AI தயார்',
  'Language': 'மொழி',
  // login
  'Crop disease & pest detection': 'பயிர் நோய் மற்றும் பூச்சி கண்டறிதல்',
  'Change': 'மாற்று',
  'Server changed — please sign in to the new server.':
      'சர்வர் மாறியது — புதிய சர்வரில் மீண்டும் உள்நுழையவும்.',
  'Search Wi-Fi for the server': 'Wi-Fi-யில் சர்வரைத் தேடு',
  'Looking for the AGROBOTAI laptop on this Wi-Fi…':
      'இந்த Wi-Fi-யில் AGROBOTAI லேப்டாப்பைத் தேடுகிறது…',
  'Checking server…': 'சர்வரைச் சரிபார்க்கிறது…',
  'Server reachable': 'சர்வர் இணைந்தது',
  'disease model': 'நோய் மாடல்',
  'pest model': 'பூச்சி மாடல்',
  'ready': 'தயார்',
  'Username': 'பயனர் பெயர்',
  'Password': 'கடவுச்சொல்',
  'Full name': 'முழு பெயர்',
  'Farm name (optional)': 'பண்ணையின் பெயர் (விருப்பம்)',
  'Village / district (optional)': 'கிராமம் / மாவட்டம் (விருப்பம்)',
  'Registration failed': 'பதிவு தோல்வியடைந்தது',
  'Sign-in failed': 'உள்நுழைவு தோல்வியடைந்தது',
  'Create farmer account': 'விவசாயி கணக்கை உருவாக்கு',
  'Sign in': 'உள்நுழை',
  'I already have an account': 'எனக்கு ஏற்கனவே கணக்கு உள்ளது',
  'New farmer? Create an account': 'புதிய விவசாயியா? கணக்கை உருவாக்குங்கள்',
  'Administrator accounts are created on the server laptop.':
      'நிர்வாகி கணக்குகள் சர்வர் லேப்டாப்பில் உருவாக்கப்படும்.',
  'At least 3 characters': 'குறைந்தது 3 எழுத்துகள்',
  'At least 8 characters': 'குறைந்தது 8 எழுத்துகள்',
  'Enter your password': 'கடவுச்சொல்லை உள்ளிடவும்',
  // scan list, offline queue, plots
  'No scan history yet. Capture a leaf image to begin.':
      'இன்னும் ஸ்கேன் எதுவும் இல்லை. தொடங்க ஒரு இலையைப் படம் எடுக்கவும்.',
  'Could not load scans': 'ஸ்கேன்களை ஏற்ற முடியவில்லை',
  'Retry': 'மீண்டும் முயற்சி',
  'Crop not identified': 'பயிர் கண்டறியப்படவில்லை',
  'Confidence': 'நம்பகத்தன்மை',
  'Plot': 'நிலம்',
  'Approved': 'ஏற்கப்பட்டது',
  'Rejected': 'நிராகரிக்கப்பட்டது',
  'Pending review': 'சரிபார்ப்பில்',
  '1 scan waiting to upload': '1 ஸ்கேன் பதிவேற்றக் காத்திருக்கிறது',
  '{n} scans waiting to upload': '{n} ஸ்கேன்கள் பதிவேற்றக் காத்திருக்கின்றன',
  'Saved on this phone; they upload automatically when the laptop is reachable.':
      'இந்த போனில் சேமிக்கப்பட்டுள்ளன; லேப்டாப் கிடைத்ததும் தானாகப் பதிவேற்றப்படும்.',
  'Upload now': 'இப்போது பதிவேற்று',
  'Uploading…': 'பதிவேற்றுகிறது…',
  '{n} uploaded': '{n} பதிவேற்றப்பட்டன',
  'Not uploaded': 'பதிவேற்றப்படவில்லை',
  'All scans': 'அனைத்தும்',
  'By plot': 'நிலம்',
  'No plots yet. When scanning, enter a plot or plant name to track recovery.':
      'இன்னும் நிலங்கள் இல்லை. ஸ்கேன் செய்யும்போது நிலம் அல்லது செடியின் பெயரை உள்ளிட்டால் குணமடைவதைக் கண்காணிக்கலாம்.',
  'Improving': 'குணமடைகிறது',
  'Getting worse': 'மோசமடைகிறது',
  'No clear change': 'தெளிவான மாற்றம் இல்லை',
  'Need 2 scans with a measured affected area to show a trend.':
      'போக்கைக் காட்ட, பாதிப்பு அளவிடப்பட்ட 2 ஸ்கேன்கள் தேவை.',
  'Affected leaf area: {first}% → {last}%':
      'பாதிக்கப்பட்ட இலைப் பகுதி: {first}% → {last}%',
  '{n} scans': '{n} ஸ்கேன்கள்',
  // scanner
  'Scan a leaf': 'இலையை ஸ்கேன் செய்',
  'Switch camera': 'கேமராவை மாற்று',
  'Starting camera…': 'கேமரா தொடங்குகிறது…',
  'Switching camera…': 'கேமரா மாறுகிறது…',
  'Camera permission needed': 'கேமரா அனுமதி தேவை',
  'Allow camera': 'கேமராவை அனுமதி',
  'Import photo instead': 'பதிலாக புகைப்படத்தைத் தேர்ந்தெடு',
  'Camera permission blocked': 'கேமரா அனுமதி தடுக்கப்பட்டுள்ளது',
  'Open settings': 'அமைப்புகளைத் திற',
  'Try again': 'மீண்டும் முயற்சிக்கவும்',
  'Camera could not start': 'கேமராவைத் தொடங்க முடியவில்லை',
  'AGROBOTAI needs the camera to photograph leaves. Tap "Allow camera" to try again.':
      'இலைகளைப் படம் எடுக்க AGROBOTAI-க்கு கேமரா தேவை. மீண்டும் முயற்சிக்க "கேமராவை அனுமதி" அழுத்தவும்.',
  'Camera permission is blocked. Open Settings → Permissions → Camera → Allow, then come back.':
      'கேமரா அனுமதி தடுக்கப்பட்டுள்ளது. அமைப்புகள் → அனுமதிகள் → கேமரா → அனுமதி என்பதைத் திறந்து, பிறகு திரும்பி வாருங்கள்.',
  'No camera was found on this device.': 'இந்தச் சாதனத்தில் கேமரா இல்லை.',
  'fill the frame with one leaf, in daylight, and hold steady.':
      'ஒரு இலை முழுவதும் தெரியும்படி, பகல் வெளிச்சத்தில், அசையாமல் பிடிக்கவும்.',
  'Gallery': 'கேலரி',
  'Capturing…': 'படம் எடுக்கிறது…',
  'Capture': 'படம் எடு',
  'Scan another leaf': 'இன்னொரு இலையை ஸ்கேன் செய்',
  'Photo not usable — please retake':
      'புகைப்படம் பயன்படவில்லை — மீண்டும் எடுக்கவும்',
  'AI model unavailable on the server': 'சர்வரில் AI மாடல் கிடைக்கவில்லை',
  'Server timed out': 'சர்வர் பதில் தாமதமானது',
  'Signed out': 'வெளியேற்றப்பட்டீர்கள்',
  'Analysis failed': 'பகுப்பாய்வு தோல்வியடைந்தது',
  'No result was saved. Your photo is kept — tap "Try again".':
      'முடிவு எதுவும் சேமிக்கப்படவில்லை. உங்கள் புகைப்படம் வைக்கப்பட்டுள்ளது — "மீண்டும் முயற்சிக்கவும்" அழுத்தவும்.',
  'Saved on this phone': 'இந்த போனில் சேமிக்கப்பட்டது',
  'The laptop could not be reached. This photo is saved on the phone and will be analysed automatically when the laptop is reachable — see My scans.':
      'லேப்டாப்பை அடைய முடியவில்லை. இந்தப் புகைப்படம் போனில் சேமிக்கப்பட்டுள்ளது; லேப்டாப் கிடைத்ததும் தானாகப் பகுப்பாய்வு செய்யப்படும் — "என் ஸ்கேன்கள்" பார்க்கவும்.',
  'Done': 'முடிந்தது',
  'Imported photo (capture time unknown)':
      'தேர்ந்தெடுத்த புகைப்படம் (எடுத்த நேரம் தெரியவில்லை)',
  'Captured {time}': 'எடுத்த நேரம் {time}',
  'Crop (optional)': 'பயிர் (விருப்பம்)',
  'Disease model supports Tomato, Potato and Bell Pepper':
      'நோய் மாடல் தக்காளி, உருளைக்கிழங்கு, குடைமிளகாய் ஆகியவற்றை மட்டும் ஆதரிக்கிறது',
  'Let the model decide': 'மாடலே முடிவு செய்யட்டும்',
  'Plot / plant name (optional)': 'நிலம் / செடி பெயர் (விருப்பம்)',
  'Use the same name each time to track recovery':
      'குணமடைவதைக் கண்காணிக்க ஒவ்வொரு முறையும் அதே பெயரைப் பயன்படுத்தவும்',
  'Analysing…': 'பகுப்பாய்வு செய்கிறது…',
  'Uploading photo and running the AI models on the laptop…':
      'புகைப்படத்தைப் பதிவேற்றி, லேப்டாப்பில் AI மாடல்களை இயக்குகிறது…',
  'The first analysis after starting the server can take up to a minute.':
      'சர்வர் தொடங்கிய பின் முதல் பகுப்பாய்வுக்கு ஒரு நிமிடம் வரை ஆகலாம்.',
  'Retake': 'மீண்டும் எடு',
  'Analyze': 'பகுப்பாய்வு செய்',
  'Tomato': 'தக்காளி',
  'Potato': 'உருளைக்கிழங்கு',
  'Bell Pepper': 'குடைமிளகாய்',
  'Green Chilli': 'பச்சை மிளகாய்',
  'Brinjal': 'கத்தரிக்காய்',
  'Corn (Maize)': 'மக்காச்சோளம்',
  'Rice (Paddy)': 'நெல்',
  'Wheat': 'கோதுமை',
  'Cotton': 'பருத்தி',
  'Sugarcane': 'கரும்பு',
  'Soybean': 'சோயாபீன்',
  // result
  'PDF report': 'PDF அறிக்கை',
  'Share report (WhatsApp…)': 'அறிக்கையைப் பகிர் (WhatsApp…)',
  'Crop': 'பயிர்',
  'Report unavailable': 'அறிக்கை கிடைக்கவில்லை',
  'Show AI focus heatmap (Grad-CAM)': 'AI கவனித்த பகுதியைக் காட்டு (Grad-CAM)',
  'Photo could not be loaded': 'புகைப்படத்தை ஏற்ற முடியவில்லை',
  'No photo stored for this scan':
      'இந்த ஸ்கேனுக்குப் புகைப்படம் சேமிக்கப்படவில்லை',
  'This analysis attempt failed': 'இந்தப் பகுப்பாய்வு முயற்சி தோல்வியடைந்தது',
  'Result not available': 'முடிவு கிடைக்கவில்லை',
  'Disease (leaf classifier)': 'நோய் (இலை வகைப்படுத்தி)',
  'State': 'நிலை',
  'Model prediction': 'மாடல் கணிப்பு',
  'Model version': 'மாடல் பதிப்பு',
  'Insect pests (whole-image classifier)':
      'பூச்சிகள் (முழுப் படம் வகைப்படுத்தி)',
  'Result': 'முடிவு',
  'Top model guess': 'மாடலின் முதல் யூகம்',
  'This model cannot locate or count insects — no boxes are drawn.':
      'இந்த மாடல் பூச்சிகளின் இடத்தைக் காட்டவோ எண்ணவோ முடியாது.',
  'Severity & health index': 'தீவிரம் & ஆரோக்கியக் குறியீடு',
  'Affected leaf area': 'பாதிக்கப்பட்ட இலைப் பகுதி',
  'Not applicable': 'பொருந்தாது',
  'Stage': 'கட்டம்',
  'Health index': 'ஆரோக்கியக் குறியீடு',
  'Not available': 'கிடைக்கவில்லை',
  'Record': 'பதிவு',
  'Scan ID': 'ஸ்கேன் எண்',
  'Captured': 'எடுத்த நேரம்',
  'Analysed': 'பகுப்பாய்ந்த நேரம்',
  'Inference time': 'பகுப்பாய்வு நேரம்',
  'Reviewed by': 'சரிபார்த்தவர்',
  'Review comment': 'சரிபார்ப்புக் கருத்து',
  'disease detected': 'நோய் கண்டறியப்பட்டது',
  'no disease detected': 'நோய் கண்டறியப்படவில்லை',
  'uncertain': 'உறுதியில்லை',
  'pest detected': 'பூச்சி கண்டறியப்பட்டது',
  'no pest detected': 'பூச்சி கண்டறியப்படவில்லை',
  'possible pest': 'பூச்சி இருக்கலாம்',
  'unavailable': 'கிடைக்கவில்லை',
  'failed': 'தோல்வி',
  // advice
  'Advice': 'ஆலோசனை',
  'No disease or pest was confirmed, so no treatment advice is needed.':
      'நோயோ பூச்சியோ உறுதிசெய்யப்படவில்லை, எனவே சிகிச்சை ஆலோசனை தேவையில்லை.',
  'Writing advice in {lang}… the laptop AI can take up to a minute.':
      '{lang} மொழியில் ஆலோசனை எழுதுகிறது… லேப்டாப் AI-க்கு ஒரு நிமிடம் வரை ஆகலாம்.',
  'Advice not available': 'ஆலோசனை கிடைக்கவில்லை',
  'AI advisor offline — general guidance only':
      'AI ஆலோசகர் இயங்கவில்லை — பொதுவான வழிகாட்டல் மட்டும்',
  'Source: built-in rule book (not specific to this scan)':
      'ஆதாரம்: உள்ளமைந்த விதிப் புத்தகம் (இந்த ஸ்கேனுக்கு மட்டுமானது அல்ல)',
  'Written by the laptop AI ({model}) in {s} s from the findings above. Check with your agriculture officer before spraying.':
      'மேலே உள்ள முடிவுகளிலிருந்து லேப்டாப் AI ({model}) {s} வினாடியில் எழுதியது. தெளிப்பதற்கு முன் உங்கள் வேளாண் அலுவலரிடம் கேட்கவும்.',
  'Listen': 'கேள்',
  'Stop': 'நிறுத்து',
  'Share': 'பகிர்',
  'Write again': 'மீண்டும் எழுது',
  'Ask a question': 'கேள்வி கேள்',
  'Ask about this scan': 'இந்த ஸ்கேன் பற்றிக் கேள்',
  // spray calculator
  'Spray calculator': 'தெளிப்புக் கணிப்பான்',
  'Field (acres)': 'நிலம் (ஏக்கர்)',
  'Tank (litres)': 'டேங்க் (லிட்டர்)',
  'Calculate': 'கணக்கிடு',
  'Enter the field size in acres (e.g. 0.5) and the sprayer size in litres (1 for a hand sprayer).':
      'நிலத்தின் அளவை ஏக்கரில் (எ.கா. 0.5) மற்றும் தெளிப்பான் அளவை லிட்டரில் (கைத் தெளிப்பானுக்கு 1) உள்ளிடவும்.',
  'Product': 'மருந்து',
  'Per litre': 'ஒரு லிட்டருக்கு',
  'Per tank': 'ஒரு டேங்கிற்கு',
  'Whole field': 'முழு நிலத்திற்கு',
  'Wait before harvest': 'அறுவடைக்கு முன் காத்திருக்க',
  'days': 'நாட்கள்',
  'For': 'இதற்கு',
  'Water needed': 'தேவையான நீர்',
  'tanks': 'டேங்குகள்',
  'Chemical option': 'ரசாயன வழி',
  'Organic / biological option': 'இயற்கை / உயிரியல் வழி',
  // chat
  'Voice settings': 'குரல் அமைப்புகள்',
  'Voice': 'குரல்',
  'Offline voice (laptop)': 'ஆஃப்லைன் குரல் (லேப்டாப்)',
  'Runs on the laptop GPU — works without internet':
      'லேப்டாப் GPU-வில் இயங்கும் — இணையம் தேவையில்லை',
  'Natural voice (internet)': 'இயல்பான குரல் (இணையம்)',
  'Microsoft neural voices — needs internet on the laptop':
      'Microsoft குரல்கள் — லேப்டாப்பில் இணையம் தேவை',
  'Automatic': 'தானியங்கி',
  'Natural voice when online, offline voice otherwise':
      'இணையம் இருந்தால் இயல்பான குரல், இல்லையெனில் ஆஃப்லைன் குரல்',
  'Read answers aloud automatically': 'பதில்களைத் தானாக வாசித்துக் காட்டு',
  'Using your latest scan': 'உங்கள் கடைசி ஸ்கேனைப் பயன்படுத்துகிறது',
  'About scan #{id}': 'ஸ்கேன் #{id} பற்றி',
  'General question (no scan)': 'பொதுவான கேள்வி (ஸ்கேன் இல்லை)',
  'Use my latest scan': 'என் கடைசி ஸ்கேனைப் பயன்படுத்து',
  'Ask anything about scan #{id}.': 'ஸ்கேன் #{id} பற்றி எதையும் கேளுங்கள்.',
  'Ask the farm advisor anything about your crop.':
      'உங்கள் பயிர் பற்றி பண்ணை ஆலோசகரிடம் எதையும் கேளுங்கள்.',
  'Type or tap the mic and speak in Tamil, English or any of the 12 languages. Tap the speaker on an answer to hear it.':
      'தட்டச்சு செய்யுங்கள் அல்லது மைக்கை அழுத்தி தமிழ், ஆங்கிலம் அல்லது 12 மொழிகளில் ஏதாவது ஒன்றில் பேசுங்கள். பதிலைக் கேட்க ஸ்பீக்கரை அழுத்தவும்.',
  'Thinking…': 'யோசிக்கிறது…',
  'Listening… {s}s — tap the mic again when you finish':
      'கேட்கிறது… {s} வி — முடித்ததும் மைக்கை மீண்டும் அழுத்தவும்',
  'Understanding your voice on the laptop…':
      'லேப்டாப்பில் உங்கள் குரலைப் புரிந்துகொள்கிறது…',
  'Stop and send': 'நிறுத்தி அனுப்பு',
  'Ask by voice': 'குரலில் கேள்',
  'Type or speak your question…':
      'கேள்வியைத் தட்டச்சு செய்யவும் அல்லது பேசவும்…',
  'Advisor unavailable': 'ஆலோசகர் கிடைக்கவில்லை',
  'Laptop AI': 'லேப்டாப் AI',
  'first words': 'முதல் வார்த்தைகள்',
  'Microphone permission is needed to ask by voice. Allow it in Settings → Apps → AGROBOTAI.':
      'குரலில் கேட்க மைக் அனுமதி தேவை. அமைப்புகள் → ஆப்ஸ் → AGROBOTAI-ல் அனுமதிக்கவும்.',
  // weather
  'Farm location (town or district)': 'பண்ணை இடம் (ஊர் அல்லது மாவட்டம்)',
  'Weather unavailable': 'வானிலை கிடைக்கவில்லை',
  'Temperature': 'வெப்பநிலை',
  'Humidity': 'ஈரப்பதம்',
  'Rain (now)': 'மழை (இப்போது)',
  'Wind': 'காற்று',
  'Conditions': 'வானிலை நிலை',
  'Source: {provider} • fetched {time}':
      'ஆதாரம்: {provider} • பெற்ற நேரம் {time}',
  'Next 3 days': 'அடுத்த 3 நாட்கள்',
  'rain chance': 'மழை வாய்ப்பு',
  'Disease risk from weather': 'வானிலையால் நோய் அபாயம்',
  'Highest risk': 'அதிக அபாயம்',
  'Risk is a rule-based estimate from temperature, humidity and rain; it is not a diagnosis.':
      'இந்த அபாயம் வெப்பநிலை, ஈரப்பதம், மழை ஆகியவற்றிலிருந்து கணிக்கப்பட்ட மதிப்பீடு; இது நோய் கண்டறிதல் அல்ல.',
  'Enter a location to fetch the current weather.':
      'தற்போதைய வானிலையைப் பெற இடத்தை உள்ளிடவும்.',
  'Clear sky': 'தெளிவான வானம்',
  'Mainly clear': 'பெரும்பாலும் தெளிவு',
  'Partly cloudy': 'ஓரளவு மேகமூட்டம்',
  'Overcast': 'மேகமூட்டம்',
  'Fog': 'மூடுபனி',
  'Light drizzle': 'லேசான தூறல்',
  'Drizzle': 'தூறல்',
  'Light rain': 'லேசான மழை',
  'Rain': 'மழை',
  'Heavy rain': 'கனமழை',
  'Light rain showers': 'லேசான மழைச்சாரல்',
  'Rain showers': 'மழைச்சாரல்',
  'Violent rain showers': 'பலத்த மழைச்சாரல்',
  'Thunderstorm': 'இடியுடன் கூடிய மழை',
  // sensors / IoT
  'Soil moisture': 'மண் ஈரப்பதம்',
  'Soil temperature': 'மண் வெப்பநிலை',
  'Air temperature': 'காற்று வெப்பநிலை',
  'Air humidity': 'காற்று ஈரப்பதம்',
  'Soil pH': 'மண் pH',
  'Soil EC': 'மண் EC (உப்புத்தன்மை)',
  'Nitrogen (N)': 'தழைச்சத்து (N)',
  'Phosphorus (P)': 'மணிச்சத்து (P)',
  'Potassium (K)': 'சாம்பல்சத்து (K)',
  'Soil moisture (raw ADC)': 'மண் ஈரப்பதம் (மூல மதிப்பு)',
  'Sensor status unavailable': 'சென்சார் நிலை கிடைக்கவில்லை',
  'Sensor link not set up on the laptop yet':
      'லேப்டாப்பில் சென்சார் இணைப்பு இன்னும் அமைக்கப்படவில்லை',
  'No sensor gateway has sent data yet. Values are shown only after a real reading arrives.':
      'எந்த சென்சாரும் இன்னும் தரவு அனுப்பவில்லை. உண்மையான அளவீடு வந்த பிறகே மதிப்புகள் காட்டப்படும்.',
  'Soil readings describe growing conditions; they cannot by themselves diagnose a leaf disease.':
      'மண் அளவீடுகள் வளர்ச்சிச் சூழலைக் காட்டுகின்றன; அவை மட்டுமே இலை நோயைக் கண்டறிய முடியாது.',
  'Connected': 'இணைந்துள்ளது',
  'Disconnected': 'துண்டிக்கப்பட்டது',
  'Last reading': 'கடைசி அளவீடு',
  'No data for over {s} s — the values below are the last ones received, not live.':
      '{s} வினாடிக்கு மேல் தரவு இல்லை — கீழே உள்ளவை கடைசியாகப் பெற்ற மதிப்புகள், நேரடி அல்ல.',
  'Not reported': 'அனுப்பப்படவில்லை',
  'Show last 24 hours': 'கடந்த 24 மணிநேரத்தைக் காட்டு',
  'Disease risk (sensor ML)': 'நோய் அபாயம் (சென்சார் ML)',
  'Photo + field check': 'படம் + வயல் சரிபார்ப்பு',
  'Tank-mix check': 'தொட்டி கலவை சரிபார்ப்பு',
  'Write the products you want to mix in one tank, one per line, with the form from the label.':
      'ஒரே தொட்டியில் கலக்க விரும்பும் மருந்துகளை, லேபிளில் உள்ள வடிவத்துடன், ஒரு வரிக்கு ஒன்றாக எழுதுங்கள்.',
  'Check mix': 'கலவையைச் சரிபார்',
  'Write 2 to 5 products, one per line.': '2 முதல் 5 மருந்துகளை, ஒரு வரிக்கு ஒன்றாக எழுதுங்கள்.',
  'Do not mix': 'கலக்க வேண்டாம்',
  'Mix with care': 'கவனமாகக் கலக்கவும்',
  'No known clash': 'தெரிந்த முரண்பாடு இல்லை',
  'Bordeaux mixture or lime is alkaline and spoils other pesticides. Spray it alone.':
      'போர்டோ கலவை அல்லது சுண்ணாம்பு காரத்தன்மை கொண்டது, மற்ற மருந்துகளைக் கெடுக்கும். தனியாகத் தெளிக்கவும்.',
  'Sulphur with oil (neem or spray oil) burns leaves. Never spray them together.':
      'கந்தகத்துடன் எண்ணெய் (வேப்ப எண்ணெய் அல்லது தெளிப்பு எண்ணெய்) இலைகளைக் கருக்கும். ஒன்றாகத் தெளிக்கவே வேண்டாம்.',
  'Living fungus products (Trichoderma, Beauveria) are killed by fungicides. Spray them separately.':
      'உயிருள்ள பூஞ்சை மருந்துகள் (டிரைக்கோடெர்மா, பியூவேரியா) பூஞ்சைக்கொல்லிகளால் அழியும். தனியாகத் தெளிக்கவும்.',
  'Living bacteria products (Bt, Pseudomonas) are killed by copper or antibiotics. Spray them separately.':
      'உயிருள்ள பாக்டீரியா மருந்துகள் (Bt, சூடோமோனாஸ்) தாமிரம் அல்லது ஆன்டிபயாட்டிக்கால் அழியும். தனியாகத் தெளிக்கவும்.',
  'The same chemical twice is a double dose. Use only one.': 'ஒரே மருந்து இருமுறை என்பது இரட்டை அளவு. ஒன்றை மட்டும் பயன்படுத்தவும்.',
  'Banned in India. Do not use it.': 'இந்தியாவில் தடை செய்யப்பட்டது. பயன்படுத்த வேண்டாம்.',
  'More than 3 products in one tank often clump or burn leaves. Split them into two sprays.':
      'ஒரு தொட்டியில் 3-க்கு மேற்பட்ட மருந்துகள் கட்டியாகலாம் அல்லது இலையைக் கருக்கலாம். இரண்டு தெளிப்புகளாகப் பிரிக்கவும்.',
  'Form not known. Add it from the label (WP, SC, EC, SL...) to the name.':
      'வடிவம் தெரியவில்லை. லேபிளில் உள்ளதை (WP, SC, EC, SL...) பெயருடன் சேர்க்கவும்.',
  'Fill the tank half with water, then add in this order:': 'தொட்டியில் பாதி தண்ணீர் நிரப்பி, இந்த வரிசையில் சேர்க்கவும்:',
  'Stir after each one, then fill up with water.': 'ஒவ்வொன்றுக்கும் பின் கலக்கி, பின்னர் தண்ணீரால் நிரப்பவும்.',
  'Always do a jar test first: mix a little of each in a glass of water. If it clumps, separates or gets hot, do not mix. A label that says "do not mix" always wins.':
      'முதலில் ஜாடி சோதனை செய்யுங்கள்: ஒவ்வொன்றிலும் சிறிது ஒரு கிளாஸ் தண்ணீரில் கலக்கவும். கட்டியானால், பிரிந்தால் அல்லது சூடானால் கலக்க வேண்டாம். "கலக்க வேண்டாம்" என லேபிள் சொன்னால் அதுவே இறுதி.',
  'water-soluble fertiliser / bags': 'நீரில் கரையும் உரம் / பைகள்',
  'dry powder or granules': 'உலர் தூள் அல்லது குருணை',
  'liquid suspension': 'திரவ கலவை (SC)',
  'oil-based liquid': 'எண்ணெய் சார்ந்த திரவம் (EC)',
  'solution': 'கரைசல் (SL)',
  'sticker / surfactant': 'ஒட்டும் திரவம்',
  'unknown form': 'தெரியாத வடிவம்',
  'Based on {w} days of village weather and {s} days of your field sensors.':
      '{w} நாள் ஊர் வானிலை மற்றும் {s} நாள் உங்கள் வயல் சென்சார் அளவீடுகளின் அடிப்படையில்.',
  '(no rain data)': '(மழை அளவு இல்லை)',
  'The weather favoured {d} on {k} of the last {n} days: it fits what the photo shows.':
      'கடந்த {n} நாட்களில் {k} நாட்கள் வானிலை {d}-க்கு சாதகமாக இருந்தது: படம் காட்டுவதுடன் பொருந்துகிறது.',
  'Only {k} of the last {n} days favoured {d}. Check a few more leaves to be sure.':
      'கடந்த {n} நாட்களில் {k} நாள் மட்டுமே {d}-க்கு சாதகம். உறுதிசெய்ய இன்னும் சில இலைகளைப் பாருங்கள்.',
  'None of the last {n} days favoured {d}. Check other leaves or scan again before spraying.':
      'கடந்த {n} நாட்களில் எந்த நாளும் {d}-க்கு சாதகமில்லை. தெளிப்பதற்கு முன் மற்ற இலைகளைப் பாருங்கள் அல்லது மீண்டும் ஸ்கேன் செய்யுங்கள்.',
  'Healthy now, but the last {n} days favoured {list}. Check leaves every 2-3 days.':
      'இப்போது ஆரோக்கியம், ஆனால் கடந்த {n} நாட்கள் {list}-க்கு சாதகம். 2-3 நாட்களுக்கு ஒருமுறை இலைகளைப் பாருங்கள்.',
  'The last {n} days did not favour common leaf diseases.': 'கடந்த {n} நாட்கள் பொதுவான இலை நோய்களுக்கு சாதகமில்லை.',
  'Weather does not drive this problem (virus or mite), so this check does not apply.':
      'இந்தப் பிரச்சினை வானிலையால் வருவதில்லை (வைரஸ் அல்லது சிலந்திப்பேன்), எனவே இந்தச் சரிபார்ப்பு பொருந்தாது.',
  'Set your village in your profile to compare with the weather.': 'வானிலையுடன் ஒப்பிட உங்கள் சுயவிவரத்தில் ஊரைச் சேர்க்கவும்.',
  'Past weather is not available now (no internet?).': 'கடந்த வானிலை இப்போது கிடைக்கவில்லை (இணையம் இல்லையா?).',
  'No weather rule for this disease yet.': 'இந்த நோய்க்கு இன்னும் வானிலை விதி இல்லை.',
  '{p}% (learned from {n} labelled photos)': '{p}% ({n} சரிபார்த்த படங்களிலிருந்து கற்றது)',
  'Learning: {d} disease and {h} healthy photos so far, needs {n} of each':
      'கற்கிறது: இதுவரை {d} நோய், {h} ஆரோக்கிய படங்கள்; ஒவ்வொன்றிலும் {n} தேவை',
  'Needs more readings from the last 3 days': 'கடந்த 3 நாட்களின் அளவீடுகள் இன்னும் தேவை',
  'Not enough readings in the last 24 hours to draw a trend.':
      'கடந்த 24 மணிநேரத்தில் போக்கைக் காட்டப் போதுமான அளவீடுகள் இல்லை.',
  '{n} readings in the last 24 hours': 'கடந்த 24 மணிநேரத்தில் {n} அளவீடுகள்',
  '{n} s ago': '{n} வினாடி முன்',
  '{n} min ago': '{n} நிமிடம் முன்',
  '{n} h ago': '{n} மணிநேரம் முன்',
  'Connect your Raspberry Pi': 'உங்கள் Raspberry Pi-ஐ இணைக்கவும்',
  // field alerts
  'Field alert': 'வயல் எச்சரிக்கை',
  'Field alerts': 'வயல் எச்சரிக்கைகள்',
  'Soil is dry ({value}% moisture at {device}). Water the field.':
      'மண் உலர்ந்துள்ளது ({device}: ஈரப்பதம் {value}%). நிலத்திற்கு நீர் பாய்ச்சவும்.',
  'Soil is waterlogged ({value}% moisture at {device}). Stop irrigation and drain the excess water.':
      'மண்ணில் நீர் தேங்கியுள்ளது ({device}: ஈரப்பதம் {value}%). பாசனத்தை நிறுத்தி, அதிக நீரை வடிக்கவும்.',
  'Very hot air ({value} °C at {device}). Irrigate in the evening and watch for wilting.':
      'காற்று வெப்பநிலை மிக அதிகம் ({device}: {value} °C). மாலையில் நீர் பாய்ச்சி, வாடுதலைக் கவனிக்கவும்.',
  'Cool and very humid ({value}% humidity at {device}): high risk of blight. Inspect the leaves today.':
      'குளிர்ந்த, மிக ஈரமான வானிலை ({device}: ஈரப்பதம் {value}%): கருகல் நோய் அபாயம் அதிகம். இன்றே இலைகளைச் சரிபார்க்கவும்.',
  'Leaf wetness': 'இலை ஈரம்',
  'Leaf wetness (raw ADC)': 'இலை ஈரம் (மூல மதிப்பு)',
  'Light': 'வெளிச்சம்',
  'Battery': 'மின்கலம்',
  'Solar power (+ charging, − in use)': 'சூரிய மின்சாரம் (+ சார்ஜ் ஆகிறது, − பயன்பாடு)',
  'Leaf temperature': 'இலை வெப்பநிலை',
  'Watering': 'நீர்ப்பாசனம்',
  'Paused': 'நிறுத்தப்பட்டுள்ளது',
  'The first photo gave no sure answer, so the kit took a second photo with its own light.': 'முதல் படத்தில் உறுதியான முடிவு கிடைக்கவில்லை, அதனால் கருவி தன் விளக்கொளியில் இரண்டாவது படம் எடுத்தது.',
  'Still not sure. Show this photo to an agriculture officer.': 'இன்னும் உறுதியில்லை. இந்தப் படத்தை வேளாண் அலுவலரிடம் காட்டுங்கள்.',
  'The leaves were wet and this disease spreads in water, so automatic watering paused for up to {n} h.': 'இலைகள் ஈரமாக இருந்தன, இந்த நோய் நீரில் பரவும். அதனால் தானியங்கி நீர்ப்பாசனம் {n} மணி நேரம் வரை நிறுத்தப்பட்டது.',
  'The leaf was hotter than the air (a thirsty plant), so watering was not paused.': 'இலை காற்றை விட வெப்பமாக இருந்தது (செடிக்குத் தண்ணீர் தேவை), அதனால் நீர்ப்பாசனம் நிறுத்தப்படவில்லை.',
  'Last photo from the field camera': 'வயல் கேமராவின் கடைசிப் படம்',
  'The two photos gave different answers.': 'இரண்டு படங்களும் வெவ்வேறு முடிவைத் தந்தன.',
  'Water tank': 'தண்ணீர்த் தொட்டி',
  'Has water': 'தண்ணீர் உள்ளது',
  'Empty': 'காலி',
  'Water now': 'இப்போது நீர் பாய்ச்சு',
  'Take photo now': 'இப்போது படம் எடு',
  'Start the pump in the field now?': 'வயலில் பம்பை இப்போது இயக்கவா?',
  'Sent. The pump starts in a few seconds, unless the tank is empty or the daily limit is reached.':
      'அனுப்பப்பட்டது. தொட்டி காலியாக இல்லாமலும் தினசரி வரம்பு முடியாமலும் இருந்தால், சில வினாடிகளில் பம்ப் இயங்கும்.',
  'Sent. The new photo appears in your scans in about half a minute.':
      'அனுப்பப்பட்டது. புதிய படம் சுமார் அரை நிமிடத்தில் உங்கள் ஸ்கேன்களில் தெரியும்.',
  'Pump runs in 24 h': '24 மணி நேரத்தில் பம்ப் இயங்கிய முறை',
  'Leaves have been wet for {value} hours at {device}: high risk of fungal disease. Inspect the leaves today.':
      '{device}: இலைகள் {value} மணி நேரமாக ஈரமாக உள்ளன. பூஞ்சை நோய் அபாயம் அதிகம். இன்றே இலைகளைச் சரிபார்க்கவும்.',
  'Leaves are {value} °C hotter than the air at {device}: the plants are short of water. Check the soil and water them.':
      '{device}: இலைகள் காற்றை விட {value} °C அதிகச் சூடாக உள்ளன. செடிகளுக்குத் தண்ணீர் போதவில்லை. மண்ணைச் சரிபார்த்துத் தண்ணீர் பாய்ச்சவும்.',
  'Frost risk: {value} °C at {device}. Cover young plants tonight and water the field lightly in the evening.':
      '{device}: உறைபனி அபாயம் ({value} °C). இன்றிரவு இளம் செடிகளை மூடவும்; மாலையில் வயலுக்கு லேசாகத் தண்ணீர் பாய்ச்சவும்.',
  'Soil is very hot ({value} °C at {device}). Cover the soil with dry leaves or straw and water in the evening.':
      '{device}: மண் மிகவும் சூடாக உள்ளது ({value} °C). மண்ணைக் காய்ந்த இலை அல்லது வைக்கோலால் மூடவும்; மாலையில் தண்ணீர் பாய்ச்சவும்.',
  'The water tank at {device} is empty. The pump stays off until you fill it.':
      '{device}: தண்ணீர்த் தொட்டி காலியாக உள்ளது. நீங்கள் நிரப்பும் வரை பம்ப் இயங்காது.',
  'Sensor {device} has sent no data for {value} min.':
      'சென்சார் {device} {value} நிமிடங்களாகத் தரவு அனுப்பவில்லை.',
  // weather app view
  'Today': 'இன்று',
  'Tomorrow': 'நாளை',
  'Mon': 'திங்கள்',
  'Tue': 'செவ்வாய்',
  'Wed': 'புதன்',
  'Thu': 'வியாழன்',
  'Fri': 'வெள்ளி',
  'Sat': 'சனி',
  'Sun': 'ஞாயிறு',
  'Now': 'இப்போது',
  'Next 24 hours': 'அடுத்த 24 மணிநேரம்',
  'Daily forecast': 'தினசரி முன்னறிவிப்பு',
  // watering advice
  'Watering advice': 'நீர் பாய்ச்சும் ஆலோசனை',
  'Soil is dry ({moisture}%) and no rain is expected — water today.':
      'மண் உலர்ந்துள்ளது ({moisture}%), மழை எதிர்பார்க்கப்படவில்லை — இன்றே நீர் பாய்ச்சவும்.',
  'Soil is dry ({moisture}%) but {rain} mm of rain is expected in 2 days — water lightly only if plants wilt.':
      'மண் உலர்ந்துள்ளது ({moisture}%), ஆனால் 2 நாட்களில் {rain} மி.மீ. மழை எதிர்பார்க்கப்படுகிறது — செடிகள் வாடினால் மட்டும் சிறிது நீர் பாய்ச்சவும்.',
  'Soil moisture is getting low ({moisture}%) — water this evening.':
      'மண் ஈரப்பதம் குறைந்து வருகிறது ({moisture}%) — இன்று மாலை நீர் பாய்ச்சவும்.',
  'Rain is expected ({rain} mm in 2 days) — skip watering. Soil moisture is {moisture}%.':
      'மழை எதிர்பார்க்கப்படுகிறது (2 நாட்களில் {rain} மி.மீ.) — நீர் பாய்ச்ச வேண்டாம். மண் ஈரப்பதம் {moisture}%.',
  'Soil moisture is good ({moisture}%) — no watering needed now.':
      'மண் ஈரப்பதம் போதுமானது ({moisture}%) — இப்போது நீர் பாய்ச்சத் தேவையில்லை.',
  'Soil is waterlogged ({moisture}%) — do not water; drain the extra water.':
      'மண்ணில் நீர் தேங்கியுள்ளது ({moisture}%) — நீர் பாய்ச்ச வேண்டாம்; அதிக நீரை வடிக்கவும்.',
  'No soil sensor connected. {rain} mm of rain is expected in the next 2 days — you can probably skip watering.':
      'மண் சென்சார் இணைக்கப்படவில்லை. அடுத்த 2 நாட்களில் {rain} மி.மீ. மழை எதிர்பார்க்கப்படுகிறது — பெரும்பாலும் நீர் பாய்ச்சத் தேவையில்லை.',
  'No soil sensor connected — check the soil by hand before watering.':
      'மண் சென்சார் இணைக்கப்படவில்லை — நீர் பாய்ச்சும் முன் மண்ணைக் கையால் தொட்டுப் பார்க்கவும்.',
  'Rain forecast, today + tomorrow: {rain} mm (chance up to {chance}%).':
      'மழை முன்னறிவிப்பு, இன்று + நாளை: {rain} மி.மீ. (வாய்ப்பு {chance}% வரை).',
  // farm diary
  'Diary': 'குறிப்பேடு',
  'Spray': 'மருந்து தெளிப்பு',
  'Fertilizer': 'உரம்',
  'Irrigation': 'நீர் பாசனம்',
  'Sowing': 'விதைப்பு',
  'Weeding': 'களை எடுப்பு',
  'Harvest': 'அறுவடை',
  'Note': 'குறிப்பு',
  'Farm diary reminder': 'பண்ணை நாட்குறிப்பு நினைவூட்டல்',
  'Saved in the farm diary': 'பண்ணை நாட்குறிப்பில் சேமிக்கப்பட்டது',
  'Reminder set for {date} 8:00':
      '{date} காலை 8:00-க்கு நினைவூட்டல் அமைக்கப்பட்டது',
  'Reminder date has passed': 'நினைவூட்டல் தேதி கடந்துவிட்டது',
  'Delete this diary entry?': 'இந்தக் குறிப்பை நீக்கவா?',
  'Cancel': 'ரத்து',
  'Delete': 'நீக்கு',
  'Add diary entry': 'நாட்குறிப்பில் சேர்',
  'Could not load the diary': 'நாட்குறிப்பை ஏற்ற முடியவில்லை',
  'No diary entries yet. Record each spray, fertiliser or watering to keep track and get reminders.':
      'இன்னும் குறிப்புகள் இல்லை. ஒவ்வொரு மருந்து தெளிப்பு, உரம், நீர் பாய்ச்சலையும் பதிவு செய்தால் கணக்கும் நினைவூட்டலும் கிடைக்கும்.',
  'Upcoming reminders': 'வரவிருக்கும் நினைவூட்டல்கள்',
  'Reminder': 'நினைவூட்டல்',
  'Plot / plant name': 'நிலம் / செடி பெயர்',
  'What was done': 'என்ன செய்யப்பட்டது',
  'Product (e.g. Neem oil)': 'மருந்து / பொருள் (எ.கா. வேப்ப எண்ணெய்)',
  'Quantity': 'அளவு',
  'Cost (₹)': 'செலவு (₹)',
  'Done on': 'செய்த தேதி',
  'Add a reminder (optional)': 'நினைவூட்டல் சேர் (விருப்பம்)',
  'Enter the plot name, and the cost as a number (or leave it empty).':
      'நிலத்தின் பெயரை உள்ளிடவும்; செலவை எண்ணாக உள்ளிடவும் (அல்லது காலியாக விடவும்).',
  'Saving…': 'சேமிக்கிறது…',
  'Save': 'சேமி',
  // disease & pest guide
  'Guide': 'வழிகாட்டி',
  'Could not load the guide': 'வழிகாட்டியை ஏற்ற முடியவில்லை',
  'Search diseases and pests': 'நோய்கள், பூச்சிகளைத் தேடுக',
  'Insect pests': 'பூச்சிகள்',
  'Translating with the laptop AI…': 'லேப்டாப் AI மூலம் மொழிபெயர்க்கிறது…',
  'Shown in English': 'ஆங்கிலத்தில் காட்டப்படுகிறது',
  'Machine-translated': 'இயந்திர மொழிபெயர்ப்பு',
  'Translated by the laptop AI. If something is unclear, check the English text or ask your agriculture officer.':
      'லேப்டாப் AI மொழிபெயர்த்தது. ஏதேனும் தெளிவில்லை என்றால் ஆங்கில உரையைப் பார்க்கவும் அல்லது வேளாண் அலுவலரிடம் கேட்கவும்.',
  'English': 'ஆங்கிலம்',
  'Facts': 'தகவல்கள்',
  'Show in my language': 'என் மொழியில் காட்டு',
  'Show the English original': 'ஆங்கில மூலத்தைக் காட்டு',
  'General guidance from verified sources. Follow the product label and your agriculture officer before using any chemical.':
      'சரிபார்க்கப்பட்ட மூலங்களிலிருந்து பொதுவான வழிகாட்டல். எந்த ரசாயனத்தையும் பயன்படுத்தும் முன் லேபிளையும் வேளாண் அலுவலர் அறிவுரையையும் பின்பற்றவும்.',
  // field model: other plants
  'Not tomato, potato or bell pepper':
      'தக்காளி, உருளைக்கிழங்கு, குடைமிளகாய் அல்ல',
  'This leaf does not look like Tomato, Potato, Bell Pepper - the only crops the disease model knows - so no diagnosis was made.':
      'இந்த இலை தக்காளி, உருளைக்கிழங்கு அல்லது குடைமிளகாய் போலத் தெரியவில்லை — நோய் மாடல் இந்த மூன்று பயிர்களை மட்டுமே அறியும் — எனவே நோய் கண்டறியப்படவில்லை.',
  'not a supported crop': 'ஆதரிக்கப்படாத பயிர்',
  'unsupported crop': 'ஆதரிக்கப்படாத பயிர்',
  // server device (Raspberry Pi) card
  'Server device': 'சர்வர் சாதனம்',
  'CPU temperature': 'CPU வெப்பநிலை',
  'Power': 'மின்சாரம்',
  'OK': 'சரி',
  'Low': 'குறைவு',
  'Memory used': 'நினைவகப் பயன்பாடு',
  'Storage free': 'காலி சேமிப்பிடம்',
  '{free} of {total} GB': '{total} GB-இல் {free}',
  'Running for': 'இயங்கும் நேரம்',
  '{h} h {m} min': '{h} மணி {m} நிமி',
  'Device warning': 'சாதன எச்சரிக்கை',
  'Low voltage right now. Use a 5 V 3 A charger.':
      'இப்போது மின்னழுத்தம் குறைவு. 5 V 3 A சார்ஜரைப் பயன்படுத்தவும்.',
  'Low voltage happened since the Pi started. The charger may be weak.':
      'Pi தொடங்கியதிலிருந்து மின்னழுத்தம் குறைந்தது. சார்ஜர் பலவீனமாக இருக்கலாம்.',
  'The Pi is too hot. Keep it in shade with air flow.':
      'Pi மிகவும் சூடாக உள்ளது. நிழலிலும் காற்றோட்டத்திலும் வைக்கவும்.',
  'Turn off Pi': 'Pi-ஐ அணை',
  'Turn off': 'அணை',
  'Turn off the Raspberry Pi?': 'Raspberry Pi-ஐ அணைக்கவா?',
  'Scanning stops until someone plugs the Pi in again.':
      'Pi-ஐ மீண்டும் மின்சாரத்தில் இணைக்கும் வரை ஸ்கேன் செய்ய முடியாது.',
  'The Raspberry Pi is turning off. Wait 20 seconds before unplugging it; plug it in again to start it.':
      'Raspberry Pi அணைகிறது. பிளக்கை எடுக்கும் முன் 20 வினாடிகள் காத்திருக்கவும்; மீண்டும் தொடங்க பிளக்கை இணைக்கவும்.',
  'Turns off by itself after {h} h without use. Plug it in again to start it.':
      'பயன்படுத்தாமல் {h} மணி நேரம் ஆனால் தானாக அணையும். மீண்டும் தொடங்க பிளக்கை இணைக்கவும்.',
  // spray planner
  'Spray planner': 'மருந்து தெளிப்பு திட்டம்',
  'Good time to spray now': 'இப்போது தெளிக்க நல்ல நேரம்',
  'Not now': 'இப்போது வேண்டாம்',
  'Night': 'இரவு',
  'Raining': 'மழை பெய்கிறது',
  'Rain expected within 6 h': '6 மணி நேரத்திற்குள் மழை எதிர்பார்க்கப்படுகிறது',
  'Too windy (spray drifts)': 'காற்று அதிகம் (மருந்து பறந்துவிடும்)',
  'Air too calm (fine spray drifts)':
      'காற்று மிகக் குறைவு (நுண்ணிய துளிகள் மிதந்து செல்லும்)',
  'Too hot (spray dries before it works)':
      'வெப்பம் அதிகம் (மருந்து வேலை செய்யும் முன் உலர்ந்துவிடும்)',
  'Wind not known': 'காற்றின் வேகம் தெரியவில்லை',
  'No forecast': 'முன்னறிவிப்பு இல்லை',
  'No safe 2-hour spraying window in the next 24 hours.':
      'அடுத்த 24 மணி நேரத்தில் 2 மணி நேர பாதுகாப்பான தெளிப்பு நேரம் இல்லை.',
  'Best time: {day} {span}': 'சிறந்த நேரம்: {day} {span}',
  'Save in farm diary': 'பண்ணை நாட்குறிப்பில் சேமி',
  'Spray today': 'இன்று மருந்து தெளிக்கவும்',
  'Best spraying time: {span}': 'சிறந்த தெளிப்பு நேரம்: {span}',
  'Checks: no rain for 6 h, wind 3–15 km/h, below 32 °C, daylight. Always follow the product label.':
      'சோதனைகள்: 6 மணி நேரம் மழை இல்லை, காற்று 3–15 கி.மீ/மணி, 32 °C-க்கு கீழ், பகல் நேரம். எப்போதும் மருந்து லேபிளைப் பின்பற்றவும்.',
  'Enter your village or town to plan spraying.':
      'தெளிப்பைத் திட்டமிட உங்கள் கிராமம் அல்லது ஊரை உள்ளிடவும்.',
  // market prices
  'Market prices': 'சந்தை விலை',
  'Where the money goes': 'பணம் எங்கே செல்கிறது',
  'Remind me to scan again in 7 days':
      '7 நாட்களில் மீண்டும் ஸ்கேன் செய்ய நினைவூட்டு',
  'Scan the leaf again': 'இலையை மீண்டும் ஸ்கேன் செய்யவும்',
  'Free expert help: Kisan Call Centre':
      'இலவச நிபுணர் உதவி: கிசான் கால் சென்டர்',
  'Toll-free, 6 am to 10 pm, in your language. Tell them the result above.':
      'கட்டணமில்லா எண், காலை 6 முதல் இரவு 10 வரை, உங்கள் மொழியில். மேலே உள்ள முடிவை அவர்களிடம் சொல்லுங்கள்.',
  'Copy number': 'எண்ணை நகலெடு',
  'Number copied: paste it in the phone app':
      'எண் நகலெடுக்கப்பட்டது: அழைப்பு செயலியில் ஒட்டவும்',
  'Offline: showing the guide saved on this phone':
      'இணைப்பு இல்லை: இந்த போனில் சேமித்த வழிகாட்டி காட்டப்படுகிறது',
  'Spray window: {span}': 'தெளிக்க ஏற்ற நேரம்: {span}',
  'No safe spraying window in the next 24 h':
      'அடுத்த 24 மணி நேரத்தில் தெளிக்க ஏற்ற நேரம் இல்லை',
  '{n} reminders today': 'இன்று {n} நினைவூட்டல்கள்',
  '{n} alerts': '{n} எச்சரிக்கைகள்',
  '1 alert': '1 எச்சரிக்கை',
  '1 reminder today': 'இன்று 1 நினைவூட்டல்',
  'Nothing needs attention': 'கவனிக்க வேண்டியது எதுவும் இல்லை',
  '{name}: {n} confirmed scans near you':
      '{name}: உங்கள் அருகில் {n} உறுதியான ஸ்கேன்கள்',
  'Last 7 days: {scans} scans • spent ₹{spent} • earned ₹{earned}':
      'கடந்த 7 நாட்கள்: {scans} ஸ்கேன்கள் • செலவு ₹{spent} • வருவாய் ₹{earned}',
  'Your farm week': 'உங்கள் பண்ணை வாரம்',
  'Open AGROBOTAI to see this week\'s scans, costs and reminders.':
      'இந்த வாரத்தின் ஸ்கேன்கள், செலவுகள், நினைவூட்டல்களைப் பார்க்க AGROBOTAI-ஐத் திறக்கவும்.',
  'The Raspberry Pi is very hot ({value} °C). Move it to shade or give it more air.':
      'Raspberry Pi மிகவும் சூடாக உள்ளது ({value} °C). நிழலுக்கு மாற்றவும் அல்லது காற்றோட்டம் கொடுக்கவும்.',
  'The Raspberry Pi is not getting enough power. Use its original power supply and a short cable.':
      'Raspberry Pi-க்கு போதிய மின்சாரம் கிடைக்கவில்லை. அதன் அசல் அடாப்டரையும் குட்டையான கேபிளையும் பயன்படுத்தவும்.',
  'Home garden mode (tap for farm mode)':
      'வீட்டுத் தோட்ட முறை (பண்ணை முறைக்குத் தட்டவும்)',
  'Farm mode (tap for home garden mode)':
      'பண்ணை முறை (வீட்டுத் தோட்ட முறைக்குத் தட்டவும்)',
  'Farm mode: field sizes in acres, market prices and fertilizer bags are shown.':
      'பண்ணை முறை: ஏக்கர் அளவுகள், சந்தை விலை, உர மூட்டைகள் காட்டப்படும்.',
  'Home garden mode: spray doses per litre for pots; market prices and fertilizer bags are hidden.':
      'வீட்டுத் தோட்ட முறை: தொட்டிகளுக்கு லிட்டருக்கான தெளிப்பு அளவு; சந்தை விலை, உர மூட்டைகள் மறைக்கப்படும்.',
  'Sprayer (litres)': 'தெளிப்பான் (லிட்டர்)',
  'First scan': 'முதல் ஸ்கேன்',
  'Latest scan': 'சமீபத்திய ஸ்கேன்',
  'Speak the note': 'குறிப்பைப் பேசிச் சொல்லுங்கள்',
  'Listening… tap the microphone to stop':
      'கேட்கிறது… நிறுத்த மைக்கைத் தட்டவும்',
  'Share records (Excel file)': 'பதிவுகளைப் பகிர் (Excel கோப்பு)',
  'Disease alerts near you': 'உங்கள் பகுதியில் நோய் எச்சரிக்கை',
  'No disease or pest was confirmed near {place} in the last {days} days.':
      'கடந்த {days} நாட்களில் {place} அருகில் நோய் அல்லது பூச்சி எதுவும் உறுதிசெய்யப்படவில்லை.',
  '{n} confirmed scans • last on {date}':
      '{n} உறுதியான ஸ்கேன்கள் • கடைசியாக {date}',
  'Found by other farmers near {place} in the last {days} days. Check your crop for the same signs.':
      'கடந்த {days} நாட்களில் {place} அருகில் மற்ற விவசாயிகள் கண்டறிந்தவை. உங்கள் பயிரிலும் இதே அறிகுறிகள் உள்ளதா எனப் பாருங்கள்.',
  'I sprayed this today': 'இன்று இதைத் தெளித்தேன்',
  'If sprayed today, harvest from': 'இன்று தெளித்தால், அறுவடை செய்யலாம்',
  'Safe to harvest': 'அறுவடை செய்யலாம்',
  'Repeat reminder': 'நினைவூட்டலை மீண்டும் செய்',
  'Does not repeat': 'மீண்டும் வேண்டாம்',
  'Every day': 'தினமும்',
  'Every 2 days': '2 நாட்களுக்கு ஒருமுறை',
  'Every 3 days': '3 நாட்களுக்கு ஒருமுறை',
  'Every week': 'வாரம் ஒருமுறை',
  'Every 2 weeks': '2 வாரங்களுக்கு ஒருமுறை',
  'Every 30 days': '30 நாட்களுக்கு ஒருமுறை',
  'Every {n} days': '{n} நாட்களுக்கு ஒருமுறை',
  'Labour': 'கூலி வேலை',
  'Sale (money received)': 'விற்பனை (கிடைத்த பணம்)',
  'Amount received (₹)': 'கிடைத்த தொகை (₹)',
  'Profit & expenses': 'லாபம் & செலவு',
  'Spent': 'செலவு',
  'Earned': 'வருவாய்',
  'All plots': 'அனைத்து நிலங்கள்',
  'Profit = money from sales − all costs written in the diary.':
      'லாபம் = விற்பனை பணம் − நாட்குறிப்பில் எழுதிய அனைத்து செலவுகள்.',
  'Fertilizer bag calculator': 'உர மூட்டை கணக்கீடு',
  'Type the N-P-K (kg) from your Soil Health Card or agriculture officer.':
      'மண் வள அட்டை அல்லது வேளாண் அலுவலர் கொடுத்த N-P-K (கிலோ) அளவை உள்ளிடவும்.',
  'Dose is': 'அளவு',
  'kg per acre': 'ஏக்கருக்கு கிலோ',
  'kg per hectare': 'ஹெக்டேருக்கு கிலோ',
  'Field size (acres)': 'நில அளவு (ஏக்கர்)',
  'Calculate bags': 'மூட்டைகளை கணக்கிடு',
  'buy {n} bags': '{n} மூட்டை வாங்கவும்',
  'Enter N, P and K as numbers (kg) and the field size in acres.':
      'N, P, K அளவுகளை (கிலோ) எண்களாகவும், நில அளவை ஏக்கரிலும் உள்ளிடவும்.',
  'DAP already gives {kg} kg more nitrogen than asked, so no urea is needed.':
      'DAP ஏற்கனவே {kg} கிலோ அதிக நைட்ரஜன் தருகிறது, யூரியா தேவையில்லை.',
  'All phosphorus from DAP, potash from MOP. Split urea into 2–3 doses as your officer advises.':
      'பாஸ்பரஸ் முழுவதும் DAP, பொட்டாஷ் MOP மூலம். யூரியாவை அலுவலர் ஆலோசனைப்படி 2–3 முறையாக பிரித்து இடவும்.',
  'Onion': 'வெங்காயம்',
  'Paddy': 'நெல்',
  'Banana': 'வாழை',
  'Maize': 'மக்காச்சோளம்',
  'Coconut': 'தேங்காய்',
  'Grapes': 'திராட்சை',
  'No prices published today for this crop in Tamil Nadu.':
      'இன்று தமிழ்நாட்டில் இந்தப் பயிருக்கு விலை வெளியிடப்படவில்லை.',
  'Price per quintal (100 kg). Source: Agmarknet, Government of India.':
      'ஒரு குவிண்டால் (100 கிலோ) விலை. ஆதாரம்: அக்மார்க்நெட், இந்திய அரசு.',
  'Market prices need a free data.gov.in API key. Register at data.gov.in and run scripts\\set_market_key.ps1.':
      'சந்தை விலைக்கு data.gov.in இலவச API key தேவை. data.gov.in-ல் பதிவு செய்து scripts\\set_market_key.ps1 இயக்கவும்.',
  // crops of the 48-class model
  'Disease model supports: {crops}': 'நோய் மாடல் ஆதரிக்கும் பயிர்கள்: {crops}',
  'Apple': 'ஆப்பிள்',
  'Grape': 'திராட்சை',
  'Orange': 'ஆரஞ்சு',
  'Peach': 'பீச்',
  'Cherry': 'செர்ரி',
  'Strawberry': 'ஸ்ட்ராபெர்ரி',
  'Squash': 'பூசணி வகை',
  'Blueberry': 'புளுபெர்ரி',
  'Raspberry': 'ராஸ்பெர்ரி',
  'Rose': 'ரோஜா',
  'Money Plant': 'மணி பிளான்ட்',
  'Hibiscus': 'செம்பருத்தி',
  'Marigold': 'செண்டுமல்லி',
  'Not a supported crop': 'ஆதரிக்கப்படாத பயிர்',
  'Ask an expert': 'நிபுணரிடம் கேளுங்கள்',
  'Your question to the expert': 'நிபுணருக்கு உங்கள் கேள்வி',
  'An agriculture officer looks at your photo and answers here.':
      'வேளாண் அலுவலர் உங்கள் படத்தைப் பார்த்து இங்கே பதில் தருவார்.',
  'What do you see? Since when? What did you spray?':
      'என்ன தெரிகிறது? எப்போதிலிருந்து? என்ன தெளித்தீர்கள்?',
  'Send': 'அனுப்பு',
  'Question sent. The answer will appear on this scan.':
      'கேள்வி அனுப்பப்பட்டது. பதில் இந்த ஸ்கேனில் தெரியும்.',
  'Answered — see Review comment below':
      'பதில் வந்தது — கீழே உள்ள கருத்தைப் பாருங்கள்',
  'Waiting for the answer': 'பதிலுக்காகக் காத்திருக்கிறது',
  'Expert answer (scan #{id}): {answer}':
      'நிபுணர் பதில் (ஸ்கேன் #{id}): {answer}',
  '1 expert answer': '1 நிபுணர் பதில்',
  '{n} expert answers': '{n} நிபுணர் பதில்கள்',
  'Make crop calendar': 'பயிர் நாட்காட்டி உருவாக்கு',
  'Sowing / transplanting date': 'விதைப்பு / நடவு தேதி',
  'Show the calendar': 'நாட்காட்டியைக் காட்டு',
  'Save as diary reminders': 'நினைவூட்டல்களாகச் சேமி',
  '{n} reminders added to the diary':
      '{n} நினைவூட்டல்கள் நாட்குறிப்பில் சேர்க்கப்பட்டன',
  'Day {n}': '{n}-வது நாள்',
  'Could not load the crop list': 'பயிர் பட்டியலை ஏற்ற முடியவில்லை',
  'Plot / field name': 'நிலம் / வயல் பெயர்',
  'Add another leaf of the same plant ({n}/3) — more accurate':
      'அதே செடியின் இன்னொரு இலையைச் சேர் ({n}/3) — துல்லியம் கூடும்',
  'Listen to the result': 'முடிவைக் கேளுங்கள்',
  'Always read aloud': 'எப்போதும் படித்துக் காட்டு',
  'Crop (for the water need)': 'பயிர் (நீர்த் தேவைக்கு)',
  'Any crop': 'எந்தப் பயிரும்',
  'Next {days} days: the forecast rain covers the crop water need.':
      'அடுத்த {days} நாட்கள்: முன்னறிவிப்பு மழையே பயிரின் நீர்த் தேவையை ஈடுசெய்யும்.',
  'Next {days} days: give about {mm} mm of water (≈ {litres} litres per acre).':
      'அடுத்த {days} நாட்கள்: சுமார் {mm} மி.மீ நீர் பாய்ச்சுங்கள் (≈ ஏக்கருக்கு {litres} லிட்டர்).',
  'Crop uses {use} mm, rain {rain} mm. Approximate: soil and watering method change it.':
      'பயிர் பயன்படுத்துவது {use} மி.மீ, மழை {rain} மி.மீ. தோராயமானது: மண்ணும் பாசன முறையும் இதை மாற்றும்.',
  'Heavy rain today ({value} mm). Do not spray; clear field drains.':
      'இன்று கனமழை ({value} மி.மீ). மருந்து தெளிக்க வேண்டாம்; வயல் வடிகால்களைச் சுத்தம் செய்யுங்கள்.',
  'Heavy rain tomorrow ({value} mm). Do not spray; harvest ripe produce today if you can.':
      'நாளை கனமழை ({value} மி.மீ). மருந்து தெளிக்க வேண்டாம்; முடிந்தால் பழுத்தவற்றை இன்றே அறுவடை செய்யுங்கள்.',
  'Very hot today ({value} °C). Water in the evening; avoid spraying at midday.':
      'இன்று கடும் வெப்பம் ({value} °C). மாலையில் நீர் பாய்ச்சுங்கள்; மதியம் தெளிக்க வேண்டாம்.',
  'Very hot tomorrow ({value} °C). Water in the evening; avoid spraying at midday.':
      'நாளை கடும் வெப்பம் ({value} °C). மாலையில் நீர் பாய்ச்சுங்கள்; மதியம் தெளிக்க வேண்டாம்.',
  'Strong wind today (gusts {value} km/h). Do not spray; support tall plants.':
      'இன்று பலத்த காற்று ({value} கி.மீ/மணி). மருந்து தெளிக்க வேண்டாம்; உயரமான செடிகளுக்கு முட்டுக் கொடுங்கள்.',
  'Strong wind tomorrow (gusts {value} km/h). Do not spray; support tall plants.':
      'நாளை பலத்த காற்று ({value} கி.மீ/மணி). மருந்து தெளிக்க வேண்டாம்; உயரமான செடிகளுக்கு முட்டுக் கொடுங்கள்.',
  'Season report (PDF)': 'பருவ அறிக்கை (PDF)',
  'Photo of my Soil Health Card': 'என் மண்வள அட்டையின் படம்',
  'From gallery': 'கேலரியிலிருந்து',
  'Could not find the fertilizer recommendation on this photo. Type the numbers instead.':
      'இந்தப் படத்தில் உரப் பரிந்துரை கிடைக்கவில்லை. எண்களைத் தட்டச்சு செய்யுங்கள்.',
  'Read from the photo. Check these numbers against your card before calculating.':
      'படத்திலிருந்து படிக்கப்பட்டது. கணக்கிடும் முன் உங்கள் அட்டையுடன் இந்த எண்களைச் சரிபாருங்கள்.',
  'Photo tip': 'படக் குறிப்பு',
  'Photo looks too dark. Move to better light and retake.':
      'படம் மிகவும் இருட்டாக உள்ளது. வெளிச்சமான இடத்தில் மீண்டும் எடுங்கள்.',
  'Photo looks too bright. Move into shade or turn off the flash and retake.':
      'படம் மிகவும் பிரகாசமாக உள்ளது. நிழலுக்குச் செல்லுங்கள் அல்லது ஃபிளாஷை அணைத்து மீண்டும் எடுங்கள்.',
  'Photo is very blurry and will be refused. Hold the phone steady, tap the leaf to focus, retake.':
      'படம் மிகவும் மங்கலாக உள்ளது, ஏற்கப்படாது. கைபேசியை அசையாமல் பிடித்து, இலையைத் தொட்டு ஃபோகஸ் செய்து மீண்டும் எடுங்கள்.',
  'Photo is a little blurry: pests are checked, but no leaf-disease result. Retake for a disease check.':
      'படம் சற்று மங்கலாக உள்ளது: பூச்சி சோதிக்கப்படும், ஆனால் இலை நோய் முடிவு கிடைக்காது. நோய் சோதனைக்கு மீண்டும் எடுங்கள்.',
  'Large text': 'பெரிய எழுத்து',
  'Normal text': 'சாதாரண எழுத்து',
  'Download offline scanner (40 MB)': 'இணைப்பில்லா ஸ்கேனரைப் பதிவிறக்கு (40 MB)',
  'Downloading offline scanner…': 'இணைப்பில்லா ஸ்கேனர் பதிவிறங்குகிறது…',
  'Offline scanner ready: leaves are checked on the phone when the laptop cannot be reached.': 'இணைப்பில்லா ஸ்கேனர் தயார்: லேப்டாப் கிடைக்காதபோது இலைகள் கைபேசியிலேயே சோதிக்கப்படும்.',
  'This server has no offline scanner yet.': 'இந்தச் சர்வரில் இணைப்பில்லா ஸ்கேனர் இன்னும் இல்லை.',
  'Download failed': 'பதிவிறக்கம் தோல்வி',
  'Offline check: {name} ({conf}%)': 'இணைப்பில்லா சோதனை: {name} ({conf}%)',
  'Offline check: not a crop the model knows': 'இணைப்பில்லா சோதனை: மாதிரிக்குத் தெரிந்த பயிர் இல்லை',
  'Offline check: not sure. Retake in daylight with one leaf filling the frame.': 'இணைப்பில்லா சோதனை: உறுதியில்லை. பகல் வெளிச்சத்தில் ஒரு இலை முழுவதும் தெரியும்படி மீண்டும் எடுங்கள்.',
  'Checked on this phone. The full result with advice and pests comes when the laptop is reachable.': 'இந்தக் கைபேசியில் சோதிக்கப்பட்டது. ஆலோசனையும் பூச்சி சோதனையும் உள்ள முழு முடிவு லேப்டாப் கிடைக்கும்போது வரும்.',
  'Spray safety': 'பாதுகாப்பாகத் தெளித்தல்',
  'Government schemes': 'அரசுத் திட்டங்கள்',
  'Link copied: paste it in the browser': 'இணைப்பு நகலெடுக்கப்பட்டது: உலாவியில் ஒட்டுங்கள்',
  'Crop rotation: what to grow next': 'பயிர் சுழற்சி: அடுத்து என்ன பயிரிடலாம்',
  'Crop insurance premium (PMFBY)': 'பயிர்க் காப்பீட்டுக் கட்டணம் (PMFBY)',
  'Last crop on this plot': 'இந்த நிலத்தில் கடைசியாகப் பயிரிட்டது',
  'Good next': 'அடுத்து நல்லது',
  'Avoid': 'தவிர்க்கவும்',
  'Season': 'பருவம்',
  'Kharif (food / oilseed crops): 2%': 'காரீப் (உணவு / எண்ணெய் வித்துப் பயிர்கள்): 2%',
  'Rabi (food / oilseed crops): 1.5%': 'ராபி (உணவு / எண்ணெய் வித்துப் பயிர்கள்): 1.5%',
  'Commercial / horticulture crops: 5%': 'வணிக / தோட்டக்கலைப் பயிர்கள்: 5%',
  'Sum insured per acre (Rs)': 'ஏக்கருக்குக் காப்பீட்டுத் தொகை (ரூ)',
  'Acres': 'ஏக்கர்',
  'Calculate premium': 'கட்டணத்தைக் கணக்கிடு',
  'Enter the sum insured per acre (from your bank) and the acres.': 'ஏக்கருக்கான காப்பீட்டுத் தொகையையும் (வங்கியிடமிருந்து) ஏக்கரையும் உள்ளிடுங்கள்.',
  'You pay Rs {pay} for a sum insured of Rs {sum}.': 'ரூ.{sum} காப்பீட்டுக்கு நீங்கள் செலுத்துவது ரூ.{pay}.',
  'The government pays the rest of the premium. Enrol through your bank or the Common Service Centre before the cut-off date.': 'மீதிக் கட்டணத்தை அரசு செலுத்தும். கடைசித் தேதிக்கு முன் வங்கி அல்லது பொது சேவை மையம் மூலம் சேருங்கள்.',
  'Labour book': 'வேலையாள் கணக்கு',
  '{days} days • paid Rs {paid}': '{days} நாட்கள் • செலுத்தியது ரூ.{paid}',
  'Add labour in the diary: worker name as the item, days as the quantity, wages as the amount.': 'நாட்குறிப்பில் கூலியைச் சேருங்கள்: பொருள் இடத்தில் வேலையாள் பெயர், அளவில் நாட்கள், தொகையில் கூலி.',
  'Black Gram': 'உளுந்து',
  'Green Gram': 'பாசிப்பயறு',
  'Cowpea': 'தட்டைப்பயறு',
  'Groundnut': 'நிலக்கடலை',
  'Cucumber': 'வெள்ளரி',
  'Pumpkin': 'பூசணி',
  'Bitter Gourd': 'பாகற்காய்',
  'Enter your app PIN': 'உங்கள் ஆப் PIN-ஐ உள்ளிடுங்கள்',
  'Unlock': 'திற',
  'Wrong PIN.': 'தவறான PIN.',
  'Too many wrong PINs. Sign out and sign in with the password.': 'பலமுறை தவறான PIN. வெளியேறி கடவுச்சொல்லுடன் மீண்டும் உள்நுழையுங்கள்.',
  'Forgot PIN? Sign out': 'PIN மறந்துவிட்டதா? வெளியேறு',
  'App PIN': 'ஆப் PIN',
  'Change or remove the app PIN': 'ஆப் PIN-ஐ மாற்று அல்லது நீக்கு',
  'Set an app PIN': 'ஆப் PIN அமை',
  'New PIN (4 to 6 digits)': 'புதிய PIN (4 முதல் 6 இலக்கங்கள்)',
  'Remove PIN': 'PIN-ஐ நீக்கு',
  'App PIN removed': 'ஆப் PIN நீக்கப்பட்டது',
  'App PIN saved. The app asks for it when opened.': 'ஆப் PIN சேமிக்கப்பட்டது. ஆப் திறக்கும்போது கேட்கும்.',
  'The PIN must be 4 to 6 digits.': 'PIN 4 முதல் 6 இலக்கங்களாக இருக்க வேண்டும்.',
  'Photo of a shop bill': 'கடை பில்லின் படம்',
  'Reading the bill…': 'பில் படிக்கப்படுகிறது…',
  'This does not look like a shop bill. Take the photo straight, in good light.': 'இது கடை பில் போலத் தெரியவில்லை. நல்ல வெளிச்சத்தில் நேராகப் படம் எடுங்கள்.',
  '{n} entries saved in the diary': '{n} பதிவுகள் நாட்குறிப்பில் சேமிக்கப்பட்டன',
  'from a bill photo': 'பில் படத்திலிருந்து',
  'Bill': 'பில்',
  'Check each line against the bill before saving.': 'சேமிக்கும் முன் ஒவ்வொரு வரியையும் பில்லுடன் சரிபாருங்கள்.',
  'Bill total': 'பில் மொத்தம்',
  'Check a pesticide bottle before spraying': 'தெளிக்கும் முன் மருந்து பாட்டிலைச் சரிபாருங்கள்',
  'This does not look like a pesticide label. Photograph the front of the bottle or packet.': 'இது மருந்து லேபிள் போலத் தெரியவில்லை. பாட்டில் அல்லது பாக்கெட்டின் முன்பக்கத்தைப் படம் எடுங்கள்.',
  'BANNED in India: {names}. Do not use it.': 'இந்தியாவில் தடை செய்யப்பட்டது: {names}. பயன்படுத்த வேண்டாம்.',
  'Waiting period {days} days: harvest from {date}.': 'காத்திருப்புக் காலம் {days} நாட்கள்: {date} முதல் அறுவடை செய்யலாம்.',
  'Read from the photo. Check the label yourself before spraying.': 'படத்திலிருந்து படிக்கப்பட்டது. தெளிக்கும் முன் லேபிளை நீங்களே சரிபாருங்கள்.',
  'This active ingredient is in the app\'s treatment list.': 'இந்த மூலப்பொருள் ஆப்பின் சிகிச்சைப் பட்டியலில் உள்ளது.',
  'Know your soil': 'உங்கள் மண்ணை அறியுங்கள்',
  'Good crops': 'ஏற்ற பயிர்கள்',
  'Tea': 'தேயிலை',
  'Coffee': 'காபி',
  'Cashew': 'முந்திரி',
  'Tapioca': 'மரவள்ளி',
  'Banana nutrients': 'வாழை ஊட்டச்சத்து',
  'Not sure about nutrients on this photo.': 'இந்தப் படத்தில் சத்து பற்றி உறுதியில்லை.',
  'No nutrient deficiency seen.': 'சத்துக் குறைபாடு தெரியவில்லை.',
  'Likely deficiency': 'சாத்தியமான குறைபாடு',
  'Check fruit or vegetable quality': 'பழம் / காய்கறி தரத்தைச் சரிபாருங்கள்',
  'Fresh': 'புதியது',
  'Rotten or damaged': 'அழுகியது அல்லது சேதமடைந்தது',
  'Not a fruit or vegetable': 'பழம் அல்லது காய்கறி அல்ல',
  'Not sure: take a closer photo of one fruit': 'உறுதியில்லை: ஒரு பழத்தை அருகில் படம் எடுங்கள்',
  'Harvest & yield': 'அறுவடை மற்றும் மகசூல்',
  'Crop prices': 'பயிர் விலைகள்',
  'Plot size in acres': 'நிலத்தின் அளவு (ஏக்கர்)',
  'Enter the size as a number of acres.': 'அளவை ஏக்கரில் எண்ணாக உள்ளிடுங்கள்.',
  'Add each harvest in the Diary (What was done: Harvest) with the crop and quantity, e.g. 8 quintal.': 'ஒவ்வொரு அறுவடையையும் டைரியில் (அறுவடை) பயிர் மற்றும் அளவுடன் சேர்க்கவும், எ.கா. 8 குவிண்டால்.',
  'No harvest or sale records yet.': 'அறுவடை அல்லது விற்பனைப் பதிவுகள் இல்லை.',
  '{n} harvest entries have no clear unit (use kg, quintal or ton).': '{n} அறுவடைப் பதிவுகளில் அலகு தெளிவாக இல்லை (கிலோ, குவிண்டால் அல்லது டன் பயன்படுத்துங்கள்).',
  'acre': 'ஏக்கர்',
  'Set plot size': 'நிலத்தின் அளவை அமைக்கவும்',
  'Change plot size': 'நிலத்தின் அளவை மாற்றவும்',
  'Profit': 'லாபம்',
  'Could not load the yield records': 'மகசூல் பதிவுகளை ஏற்ற முடியவில்லை',
  'Enter the target price as a number in Rs per kg.': 'இலக்கு விலையை கிலோவுக்கு ரூபாய் எண்ணாக உள்ளிடுங்கள்.',
  'Show': 'காட்டு',
  'Hide': 'மறை',
  'Latest price': 'சமீபத்திய விலை',
  'No price yet for this crop.': 'இந்தப் பயிருக்கு இன்னும் விலை இல்லை.',
  'Mandi': 'மண்டி',
  'Village farmers': 'கிராம விவசாயிகள்',
  'Mandi prices are not set up on the server.': 'மண்டி விலைகள் சர்வரில் அமைக்கப்படவில்லை.',
  'Sell alert': 'விற்பனை எச்சரிக்கை',
  'The price is above your target. Good time to sell.': 'விலை உங்கள் இலக்கை விட அதிகம். விற்க நல்ல நேரம்.',
  'Target price (Rs per kg)': 'இலக்கு விலை (கிலோவுக்கு ரூ)',
  'Remove target': 'இலக்கை நீக்கு',
  'My sales': 'என் விற்பனை',
  'Record sales in the Diary (Sale) with the crop name, quantity and money received.': 'டைரியில் (விற்பனை) பயிர் பெயர், அளவு, கிடைத்த பணத்துடன் பதிவு செய்யுங்கள்.',
  'Village weekly average': 'கிராமத்தின் வார சராசரி',
  'Shown when 2 or more farmers of your village sold this crop in a week.': 'உங்கள் கிராமத்தில் 2 அல்லது அதிக விவசாயிகள் ஒரு வாரத்தில் இந்தப் பயிரை விற்றால் காட்டப்படும்.',
  '{crop} price is Rs {value}/kg - above your target Rs {threshold}. Good time to sell.': '{crop} விலை கிலோ ₹{value} - உங்கள் இலக்கு ₹{threshold}-ஐ விட அதிகம். விற்க நல்ல நேரம்.',
  "Listen to today's farm news": 'இன்றைய பண்ணைச் செய்திகளைக் கேளுங்கள்',
  'Crop (e.g. Tomato)': 'பயிர் (எ.கா. தக்காளி)',
  'Quantity (e.g. 8 quintal, 350 kg)': 'அளவு (எ.கா. 8 குவிண்டால், 350 கிலோ)',
  'Reply': 'பதில்',
  'Replying to a post': 'ஒரு பதிவுக்குப் பதில்',
  'Add a photo': 'படம் சேர்',
  'Write to your village farmers': 'உங்கள் கிராம விவசாயிகளுக்கு எழுதுங்கள்',
  'No posts yet. Write the first one.': 'பதிவுகள் இல்லை. முதல் பதிவை எழுதுங்கள்.',
  'No posts yet.': 'பதிவுகள் இல்லை.',
  'The village board is not available': 'கிராமப் பலகை கிடைக்கவில்லை',
  'Could not load the village posts': 'கிராமப் பதிவுகளை ஏற்ற முடியவில்லை',
  'Village board': 'கிராமப் பலகை',
};
