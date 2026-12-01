import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:http/http.dart' as http;
import 'dart:convert';
import 'package:google_fonts/google_fonts.dart';

void main() {
  runApp(
    ChangeNotifierProvider(
      create: (_) => TranslateProvider(),
      child: const TranslateApp(),
    ),
  );
}

class TranslateApp extends StatelessWidget {
  const TranslateApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Traducteur NVIDIA',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF000000),
          brightness: Brightness.dark,
        ),
        textTheme: GoogleFonts.interTextTheme(),
        appBarTheme: const AppBarTheme(
          backgroundColor: Color(0xFF000000),
          foregroundColor: Colors.white,
          elevation: 0,
        ),
      ),
      home: const TranslateScreen(),
    );
  }
}

class TranslateProvider extends ChangeNotifier {
  bool isLoading = false;
  String translatedText = '';
  String selectedLanguage = 'French';
  String errorMessage = '';

  Future<void> translate(String text, String toLanguage) async {
    if (text.trim().isEmpty) {
      errorMessage = 'Le texte est vide';
      isLoading = false;
      notifyListeners();
      return;
    }

    errorMessage = '';
    isLoading = true;
    notifyListeners();

    try {
      final response = await http.post(
        Uri.parse('http://192.168.1.157:8000/translate'), // IP de TON TÉLÉPHONE
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          "to_language": toLanguage,
          "statement": text,
        }),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        translatedText = data['translated_text'] ?? '';
      } else {
        translatedText = 'Erreur ${response.statusCode}: ${response.body}';
      }
    } catch (e) {
      translatedText = 'Impossible de contacter le serveur\n(Assure-toi que FastAPI est lancé sur le téléphone)';
    }

    isLoading = false;
    notifyListeners();
  }
}

class TranslateScreen extends StatefulWidget  {
  const TranslateScreen({super.key});

  @override
  State<TranslateScreen> createState() => _TranslateScreenState();
}

class _TranslateScreenState extends State<TranslateScreen> {
  final TextEditingController _textController = TextEditingController();

  final List<String> languages = const [
    'French', 'English', 'Arabic', 'Spanish', 'German',
    'Chinese', 'Japanese', 'Korean', 'Russian', 'Italian',
    'Portuguese', 'Hindi', 'Turkish', 'Dutch', 'Swedish',
  ];

  @override
  void dispose() {
    _textController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final provider = Provider.of<TranslateProvider>(context);
    final theme = Theme.of(context);

    return Scaffold(
      body: Stack(
        children: [
          Container(
            decoration: const BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [Color(0xFF000000), Color(0xFF1a1a1a)],
              ),
            ),
          ),

          SafeArea(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const SizedBox(height: 40),

                  // Titre
                  Text(
                    'Traducteur NVIDIA',
                    style: GoogleFonts.inter(
                      fontSize: 42,
                      fontWeight: FontWeight.bold,
                      color: Colors.white,
                      letterSpacing: -1,
                    ),
                    textAlign: TextAlign.center,
                  ),

                  const SizedBox(height: 8),
                  Text(
                    'Nemotron 3.5 Super VL • Traduction instantanée',
                    style: GoogleFonts.inter(
                      fontSize: 16,
                      color: Colors.grey[400],
                    ),
                    textAlign: TextAlign.center,
                  ),

                  const SizedBox(height: 50),

                  // Langue cible
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.08),
                      borderRadius: BorderRadius.circular(16),
                      border: Border.all(color: Colors.white.withOpacity(0.1)),
                    ),
                    child: DropdownButton<String>(
                      value: provider.selectedLanguage,
                      hint: Text(
                        'Choisir la langue cible',
                        style: TextStyle(color: Colors.white70),
                      ),
                      isExpanded: true,
                      underline: Container(),
                      icon: const Icon(Icons.arrow_drop_down, color: Colors.white),
                      style: const TextStyle(color: Colors.white, fontSize: 18),
                      items: languages.map((lang) {
                        return DropdownMenuItem(
                          value: lang,
                          child: Text(lang),
                        );
                      }).toList(),
                      onChanged: provider.isLoading
                          ? null
                          : (String? newValue) {
                        if (newValue != null) {
                          provider.selectedLanguage = newValue;
                          provider.notifyListeners();
                        }
                      },
                    ),
                  ),

                  const SizedBox(height: 20),

                  // Champ de texte
                  Container(
                    decoration: BoxDecoration(
                      color: Colors.white.withOpacity(0.06),
                      borderRadius: BorderRadius.circular(20),
                      border: Border.all(color: Colors.white.withOpacity(0.1)),
                      boxShadow: [
                        BoxShadow(
                          color: Colors.black.withOpacity(0.2),
                          blurRadius: 20,
                          offset: const Offset(0, 10),
                        ),
                      ],
                    ),
                    child: TextField(
                      controller: _textController,
                      maxLines: 8,
                      decoration: InputDecoration(
                        hintText: 'Tapez ou colle votre texte ici...',
                        hintStyle: GoogleFonts.inter(color: Colors.grey[400]),
                        border: InputBorder.none,
                        contentPadding: const EdgeInsets.all(24),
                      ),
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 18,
                        height: 1.5,
                      ),
                      onChanged: (value) {
                        // On garde le texte en mémoire pour la prochaine version
                      },
                    ),
                  ),

                  const SizedBox(height: 8),

                  // Message d'erreur rouge
                  if (provider.errorMessage.isNotEmpty)
                    Padding(
                      padding: const EdgeInsets.only(left: 12),
                      child: Text(
                        provider.errorMessage,
                        style: const TextStyle(color: Colors.redAccent, fontSize: 14),
                      ),
                    ),

                  const SizedBox(height: 30),

                  // Bouton Traduire
                  ElevatedButton(
                    onPressed: provider.isLoading
                        ? null
                        : () async {
                      final text = _textController.text;

                      await provider.translate(
                        text,
                        provider.selectedLanguage,
                      );
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xFF000000),
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 18),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                      elevation: 0,
                    ),
                    child: provider.isLoading
                        ? const SizedBox(
                      height: 24,
                      width: 24,
                      child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2),
                    )
                        : const Text(
                      'TRADUIRE',
                      style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, letterSpacing: 1),
                    ),
                  ),

                  const SizedBox(height: 40),

                  // Résultat
                  if (provider.translatedText.isNotEmpty)
                    Container(
                      padding: const EdgeInsets.all(24),
                      decoration: BoxDecoration(
                        color: Colors.white.withOpacity(0.06),
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(color: Colors.white.withOpacity(0.1)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Résultat :',
                            style: GoogleFonts.inter(
                              fontSize: 14,
                              color: Colors.grey[400],
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            provider.translatedText,
                            style: GoogleFonts.inter(
                              fontSize: 18,
                              color: Colors.white,
                              height: 1.6,
                            ),
                          ),
                        ],
                      ),
                    ),

                  const SizedBox(height: 60),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}