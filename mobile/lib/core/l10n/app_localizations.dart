import 'package:flutter/material.dart';

class AppLocalizations {
  final Locale locale;
  AppLocalizations(this.locale);

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations) ??
        AppLocalizations(const Locale('en'));
  }

  static const supportedLocales = [
    Locale('en'),
    Locale('kn'),
    Locale('hi'),
    Locale('ta'),
    Locale('te'),
  ];

  static const Map<String, String> languageNames = {
    'en': 'English',
    'kn': 'ಕನ್ನಡ (Kannada)',
    'hi': 'हिन्दी (Hindi)',
    'ta': 'தமிழ் (Tamil)',
    'te': 'తెలుగు (Telugu)',
  };

  static final Map<String, Map<String, String>> _strings = {
    'en': {
      'app_name': 'LeafScan AI',
      'tagline': 'Scan. Detect. Protect.',
      'home': 'Home',
      'history': 'History',
      'scan': 'Scan',
      'library': 'Library',
      'profile': 'Profile',
      'scan_leaf': 'Scan Leaf',
      'upload_image': 'Upload Image',
      'recent_scans': 'Recent Scans',
      'health_stats': 'Plant Health Statistics',
      'care_tips': 'Plant Care Tips',
      'supported_plants': 'Supported Plants',
      'pos_leaf': 'Position the leaf inside the scanning area.',
      'move_closer': 'Move the camera closer.',
      'improve_light': 'Improve lighting.',
      'leaf_detected': 'Leaf detected.',
      'analyzing': 'Analyzing plant health...',
      'analysis_done': 'Analysis completed.',
      'edibility_warning':
          'Camera-based analysis cannot confirm food safety, pesticide residues, toxins, or microbial contamination.',
      'scan_again': 'Scan Again',
      'save_report': 'Save Report',
      'share_report': 'Share Report',
      'download_pdf': 'Download PDF',
      'ask_assistant': 'Ask AI Plant Assistant',
      'dark_mode': 'Dark Mode',
      'language': 'Language',
      'confidence_threshold': 'AI Confidence Threshold',
    },
    'kn': {
      'app_name': 'ಲೀಫ್‌ಸ್ಕ್ಯಾನ್ AI',
      'tagline': 'ಸ್ಕ್ಯಾನ್ ಮಾಡಿ. ಪತ್ತೆಹಚ್ಚಿ. ರಕ್ಷಿಸಿ.',
      'home': 'ಮುಖಪುಟ',
      'history': 'ಇತಿಹಾಸ',
      'scan': 'ಸ್ಕ್ಯಾನ್',
      'library': 'ಗ್ರಂಥಾಲಯ',
      'profile': 'ಪ್ರೊಫೈಲ್',
      'scan_leaf': 'ಎಲೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ',
      'upload_image': 'ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
      'recent_scans': 'ಇತ್ತೀಚಿನ ಸ್ಕ್ಯಾನ್‌ಗಳು',
      'health_stats': 'ಸಸ್ಯ ಆರೋಗ್ಯ ಅಂಕಿಅಂಶಗಳು',
      'care_tips': 'ಸಸ್ಯ ಆರೈಕೆ ಸಲಹೆಗಳು',
      'supported_plants': 'ಬೆಂಬಲಿತ ಸಸ್ಯಗಳು',
      'pos_leaf': 'ಎಲೆಯನ್ನು ಸ್ಕ್ಯಾನಿಂಗ್ ಪ್ರದೇಶದೊಳಗೆ ಇರಿಸಿ.',
      'move_closer': 'ಕ್ಯಾಮೆರಾವನ್ನು ಹತ್ತಿರ ತನ್ನಿ.',
      'improve_light': 'ಬೆಳಕನ್ನು ಹೆಚ್ಚಿಸಿ.',
      'leaf_detected': 'ಎಲೆ ಪತ್ತೆಯಾಗಿದೆ.',
      'analyzing': 'ಸಸ್ಯದ ಆರೋಗ್ಯವನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...',
      'analysis_done': 'ವಿಶ್ಲೇಷಣೆ ಪೂರ್ಣಗೊಂಡಿದೆ.',
      'edibility_warning':
          'ಕ್ಯಾಮೆರಾ ವಿಶ್ಲೇಷಣೆಯು ಆಹಾರ ಸುರಕ್ಷತೆ, ಕೀಟನಾಶಕ ಶೇಷ ಅಥವಾ ವಿಷವನ್ನು ದೃಢೀಕರಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.',
      'scan_again': 'ಮತ್ತೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ',
      'save_report': 'ವರದಿ ಉಳಿಸಿ',
      'share_report': 'ವರದಿ ಹಂಚಿಕೊಳ್ಳಿ',
      'download_pdf': 'PDF ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ',
      'ask_assistant': 'AI ಸಸ್ಯ ಸಹಾಯಕ',
      'dark_mode': 'ಡಾರ್ಕ್ ಮೋಡ್',
      'language': 'ಭಾಷೆ',
      'confidence_threshold': 'AI ವಿಶ್ವಾಸಾರ್ಹತೆ ಮಿತಿ',
    },
    'hi': {
      'app_name': 'लीफस्कैन AI',
      'tagline': 'स्कैन करें. पहचानें. बचाएं.',
      'home': 'होम',
      'history': 'इतिहास',
      'scan': 'स्कैन',
      'library': 'लाइब्रेरी',
      'profile': 'प्रोफ़ाइल',
      'scan_leaf': 'पत्ती स्कैन करें',
      'upload_image': 'फोटो अपलोड करें',
      'recent_scans': 'हाल के स्कैन',
      'health_stats': 'पौधों के स्वास्थ्य आंकड़े',
      'care_tips': 'पौधों की देखभाल के टिप्स',
      'supported_plants': 'समर्थित पौधे',
      'pos_leaf': 'पत्ती को स्कैनिंग क्षेत्र के अंदर रखें।',
      'move_closer': 'कैमरा थोड़ा पास लाएं।',
      'improve_light': 'रोशनी बढ़ाएं।',
      'leaf_detected': 'पत्ती की पहचान हो गई।',
      'analyzing': 'पौधे के स्वास्थ्य का विश्लेषण हो रहा है...',
      'analysis_done': 'विश्लेषण पूरा हुआ।',
      'edibility_warning':
          'कैमरा विश्लेषण खाद्य सुरक्षा, कीटनाशक अवशेष या विषाक्तता की पुष्टि नहीं कर सकता।',
      'scan_again': 'फिर से स्कैन करें',
      'save_report': 'रिपोर्ट सहेजें',
      'share_report': 'रिपोर्ट साझा करें',
      'download_pdf': 'PDF डाउनलोड करें',
      'ask_assistant': 'AI पौधा सहायक',
      'dark_mode': 'डार्क मोड',
      'language': 'भाषा',
      'confidence_threshold': 'AI विश्वास सीमा',
    },
    'ta': {
      'app_name': 'லீஃப்ஸ்கேன் AI',
      'tagline': 'ஸ்கேன். கண்டறிதல். பாதுகாப்பு.',
      'home': 'முகப்பு',
      'history': 'வரலாறு',
      'scan': 'ஸ்கேன்',
      'library': 'நூலகம்',
      'profile': 'சுயவிவரம்',
      'scan_leaf': 'இலையை ஸ்கேன் செய்க',
      'upload_image': 'படம் பதிவேற்றவும்',
      'recent_scans': 'சமீபத்திய ஸ்கேன்கள்',
      'health_stats': 'தாவர ஆரோக்கிய புள்ளிவிவரம்',
      'care_tips': 'தாவர பராமரிப்பு குறிப்புகள்',
      'supported_plants': 'ஆதரிக்கப்படும் தாவரங்கள்',
      'pos_leaf': 'இலையை ஸ்கேனிங் பகுதிக்குள் வைக்கவும்.',
      'move_closer': 'கேமராவை அருகில் கொண்டு வாருங்கள்.',
      'improve_light': 'வெளிச்சத்தை அதிகரிக்கவும்.',
      'leaf_detected': 'இலை கண்டறியப்பட்டது.',
      'analyzing': 'தாவர ஆரோக்கியம் பகுப்பாய்வு செய்யப்படுகிறது...',
      'analysis_done': 'பகுப்பாய்வு முடிந்தது.',
      'edibility_warning':
          'கேமரா பகுப்பாய்வு உணவு பாதுகாப்பு, பூச்சிக்கொல்லி எச்சம் அல்லது நச்சுத்தன்மையை உறுதிப்படுத்த முடியாது.',
      'scan_again': 'மீண்டும் ஸ்கேன் செய்க',
      'save_report': 'அறிக்கை சேமி',
      'share_report': 'அறிக்கை பகிர்',
      'download_pdf': 'PDF பதிவிறக்கம்',
      'ask_assistant': 'AI தாவர உதவியாளர்',
      'dark_mode': 'இருண்ட பயன்முறை',
      'language': 'மொழி',
      'confidence_threshold': 'AI நம்பிக்கை வரம்பு',
    },
    'te': {
      'app_name': 'లీఫ్‌స్కాన్ AI',
      'tagline': 'స్కాన్ చేయండి. గుర్తించండి. రక్షించండి.',
      'home': 'హోమ్',
      'history': 'చరిత్ర',
      'scan': 'స్కాన్',
      'library': 'లైబ్రరీ',
      'profile': 'ప్రొఫైల్',
      'scan_leaf': 'ఆకును స్కాన్ చేయండి',
      'upload_image': 'చిత్రాన్ని అప్‌లోడ్ చేయండి',
      'recent_scans': 'ఇటీవలి స్కాన్‌లు',
      'health_stats': 'మొక్కల ఆరోగ్య గణాంకాలు',
      'care_tips': 'మొక్కల సంరక్షణ చిట్కాలు',
      'supported_plants': 'మద్దతు ఉన్న మొక్కలు',
      'pos_leaf': 'ఆకును స్కానింగ్ ప్రాంతంలో ఉంచండి.',
      'move_closer': 'కెమెరాను దగ్గరగా తీసుకురండి.',
      'improve_light': 'వెలుతురును పెంచండి.',
      'leaf_detected': 'ఆకు గుర్తించబడింది.',
      'analyzing': 'మొక్క ఆరోగ్యాన్ని విశ్లేషిస్తున్నాము...',
      'analysis_done': 'విశ్లేషణ పూర్తయింది.',
      'edibility_warning':
          'కెమెరా విశ్లేషణ ఆహార భద్రత, పురుగుమందుల అవశేషాలు లేదా విషపూరితతను నిర్ధారించలేదు.',
      'scan_again': 'మళ్లీ స్కాన్ చేయండి',
      'save_report': 'నివేదికను సేవ్ చేయండి',
      'share_report': 'నివేదికను షేర్ చేయండి',
      'download_pdf': 'PDF డౌన్‌లోడ్ చేయండి',
      'ask_assistant': 'AI మొక్క సహాయకుడు',
      'dark_mode': 'డార్క్ మోడ్',
      'language': 'భాష',
      'confidence_threshold': 'AI నమ్మకం పరిమితి',
    },
  };

  String t(String key) {
    final map = _strings[locale.languageCode] ?? _strings['en']!;
    return map[key] ?? _strings['en']![key] ?? key;
  }
}

class AppLocalizationsDelegate extends LocalizationsDelegate<AppLocalizations> {
  const AppLocalizationsDelegate();

  @override
  bool isSupported(Locale locale) =>
      ['en', 'kn', 'hi', 'ta', 'te'].contains(locale.languageCode);

  @override
  Future<AppLocalizations> load(Locale locale) async => AppLocalizations(locale);

  @override
  bool shouldReload(covariant LocalizationsDelegate<AppLocalizations> old) => false;
}
