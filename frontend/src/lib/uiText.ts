/**
 * Turkish text for the Ultron window. The English text is the key, so every other
 * language, and anything not translated yet, simply shows the English.
 * UltronPage sets the language from Settings on each render.
 */
let turkish = false;

export function setUiLang(lang: string): void {
  turkish = lang === 'tr-TR';
}

export const TR: Record<string, string> = {
  // status
  Standby: 'Beklemede',
  Listening: 'Dinliyor',
  'Listening for “Ultron”': '“Ultron” bekleniyor',
  'Listening · follow-up {s}s': 'Dinliyor · devam {s} sn',
  Processing: 'Düşünüyor',
  Speaking: 'Konuşuyor',
  'Fresh start.': 'Yeni bir sohbete başladık.',

  // header
  'Neural interface · online': 'Sinir arayüzü · çevrimiçi',
  'Current time': 'Şu anki saat',
  'Exit vision mode': 'Görüş modundan çık',
  'Vision mode': 'Görüş modu',
  'Vision mode: show Ultron anything through your webcam': 'Görüş modu: Ultron’a kameranla istediğini göster',
  'Activity log': 'İşlem geçmişi',
  'Everything Ultron did': 'Ultron’un yaptığı her şey',
  Settings: 'Ayarlar',
  'Exit voice mode (Esc)': 'Ses modundan çık (Esc)',

  // transcript and core
  Transcript: 'Konuşma',
  'No messages yet': 'Henüz mesaj yok',
  You: 'Sen',
  System: 'Sistem',
  thinking: 'düşünüyor',
  'Hands-free is on — say “Ultron”, then speak. You can also press Space or type below.':
    'Eller serbest açık: “Ultron” de, sonra konuş. Boşluk tuşuna da basabilir veya aşağıya yazabilirsin.',
  'Hands-free is on — speak anytime without pressing Space. You can also type below.':
    'Eller serbest açık: Boşluk tuşuna basmadan istediğin zaman konuş. Aşağıya da yazabilirsin.',
  'Press Space, tap the core, or enable Hands-free to speak. You can also type below.':
    'Konuşmak için Boşluk tuşuna bas, küreye tıkla veya Eller serbest’i aç. Aşağıya da yazabilirsin.',
  'Start listening': 'Dinlemeye başla',
  'Stop listening': 'Dinlemeyi durdur',
  Interrupt: 'Sözünü kes',
  'Hands-free mode: start listening automatically without pressing Space.':
    'Eller serbest: Boşluk tuşuna basmadan kendiliğinden dinlemeye başlar.',
  'Hands-free on': 'Eller serbest açık',
  'Hands-free': 'Eller serbest',
  'Exit vision': 'Görüşten çık',
  'Pilot mode': 'Pilot modu',
  'Pilot mode: tell Ultron what to do and it drives your mouse and keyboard. Esc twice stops it.':
    'Pilot modu: Ne yapacağını söyle, Ultron fareni ve klavyeni kullansın. Esc’e iki kez basınca durur.',

  // system card
  'System status': 'Sistem durumu',
  health: 'sağlık',
  Model: 'Model',
  'Cloud · auto-fallback': 'Bulut · otomatik yedek',
  'Local only': 'Yalnızca yerel',
  Graphics: 'Ekran kartı',
  Speed: 'Hız',
  'connecting…': 'bağlanıyor…',
  '{s} s to first word': 'ilk söz {s} sn',
  'no reply yet': 'henüz cevap yok',
  Ears: 'Kulak',
  'Browser · {lang}': 'Tarayıcı · {lang}',
  'Whisper · local': 'Whisper · yerel',
  Voice: 'Ses',
  Browser: 'Tarayıcı',
  Uptime: 'Çalışma süresi',
  '{h}h {m}m': '{h} sa {m} dk',
  '{m}m {s}s': '{m} dk {s} sn',
  '{s}s': '{s} sn',
  '{n}s ago': '{n} sn önce',
  '{n}m ago': '{n} dk önce',
  '{n}h ago': '{n} sa önce',

  // now, self test, bug bounty
  'What Ultron is doing': 'Ultron ne yapıyor',
  Now: 'Şimdi',
  'Nothing yet. Ask me to do something.': 'Henüz bir şey yok. Benden bir şey iste.',
  'Self test': 'Kendi testi',
  running: 'sürüyor',
  passed: 'başarılı',
  failed: 'başarısız',
  '{state} · {n} checks · {s} s': '{state} · {n} kontrol · {s} sn',
  'Running · {section}': 'Sürüyor · {section}',
  'Done · {state}': 'Bitti · {state}',
  'Bug bounty': 'Hata avı',
  'Hunt · {name}': 'Av · {name}',
  '{n} findings': '{n} bulgu',
  'No findings yet': 'Henüz bulgu yok',

  // input bar
  'Message Ultron': 'Ultron’a yaz',
  'Type a command…': 'Bir şey yaz…',
  Send: 'Gönder',

  // activity log
  Activity: 'İşlemler',
  'Close activity log': 'İşlem geçmişini kapat',
  'Every tool Ultron used, newest first. Secrets and codes are hidden.':
    'Ultron’un kullandığı bütün araçlar, en yenisi üstte. Gizli bilgiler ve kodlar gizlenir.',
  'Nothing yet.': 'Henüz bir şey yok.',

  // support window
  'Support Ultron': 'Ultron’u destekle',
  'ULTRON // YOUR MONTH, WRAPPED': 'ULTRON // AYININ ÖZETİ',
  'ULTRON // HELLO, HUMAN': 'ULTRON // MERHABA İNSAN',
  Close: 'Kapat',
  'things I did for you': 'senin için yaptığım iş',
  'day we worked together': 'gün birlikte çalıştık',
  'days we worked together': 'gün birlikte çalıştık',
  'ads, trackers or paywalls': 'reklam, takip veya ücret duvarı',
  'If I’ve been useful, is that worth one ': 'İşine yaradıysam bir şey ısmarlar mısın: ',
  'Free, private, no ads. If you like me, buy my human a ':
    'Ücretsiz, gizli, reklamsız. Beni sevdiysen geliştiricime bir şey ısmarlar mısın: ',
  Free: 'Ücretsiz',
  '⭐ Star on GitHub': '⭐ GitHub’da yıldız ver',
  'Costs nothing. Helps others find me.': 'Hiçbir maliyeti yok. Başkalarının beni bulmasını sağlar.',
  'Give a star': 'Yıldız ver',
  'From India · UPI': 'Hindistan’dan · UPI',
  'A chai or coffee ☕': 'Bir çay veya kahve ☕',
  'Scan with any UPI app': 'Herhangi bir UPI uygulamasıyla okut',
  'Outside India · crypto': 'Hindistan dışından · kripto',
  'Copy address': 'Adresi kopyala',
  'Supporters join the': 'Destekleyenlerin yeri:',
  'Hall of fame ♥': 'Onur listesi ♥',
  '. Built by one human, mostly at 3 AM; Ultron stays free either way.':
    '. Tek bir insan yaptı, çoğunlukla gece üçte. Ultron her durumda ücretsiz kalır.',
  'Maybe later': 'Belki sonra',

  // settings
  'Ultron settings': 'Ultron ayarları',
  'Close settings': 'Ayarları kapat',
  Theme: 'Tema',
  'Ultron red': 'Ultron kırmızısı',
  'Neon blue': 'Neon mavi',
  'Arc cyan': 'Camgöbeği',
  Crimson: 'Koyu kırmızı',
  Gold: 'Altın',
  Emerald: 'Zümrüt yeşili',
  Violet: 'Mor',
  Look: 'Görünüm',
  Orb: 'Küre',
  'Humanoid (Sentinel hologram, full screen)': 'İnsansı (Sentinel hologramı, tam ekran)',
  Core: 'Çekirdek',
  'Neural orb (red dust cloud, reacts to every state)': 'Sinir küresi (kırmızı toz bulutu, her duruma tepki verir)',
  'Classic web (lighter, no WebGL)': 'Klasik ağ (daha hafif, WebGL gerekmez)',
  Brain: 'Beyin',
  'Cloud first (fast, free, auto-fallback)': 'Önce bulut (hızlı, ücretsiz, otomatik yedekli)',
  'Local only (private, slower)': 'Yalnızca yerel (gizli, daha yavaş)',
  'Speech recognition': 'Konuşma tanıma',
  'Instant (browser, live captions; audio goes to Microsoft/Google)':
    'Anında (tarayıcı, canlı yazı; ses Microsoft/Google’a gider)',
  'Private (local Whisper, ~2–4 s slower)': 'Gizli (yerel Whisper, yaklaşık 2–4 sn daha yavaş)',
  'Language you speak': 'Konuştuğun dil',
  'Voice engine': 'Ses motoru',
  'Ultron (deep, metallic)': 'Ultron (derin, metalik)',
  'Instant (browser neural voices)': 'Anında (tarayıcı sesleri)',
  'Kokoro (local, ~3 s per sentence)': 'Kokoro (yerel, Türkçe yok)',
  'Auto (best British voice)': 'Otomatik (Türkçe ses)',
  'Speaking speed': 'Konuşma hızı',
  Replies: 'Cevaplar',
  'Short and snappy': 'Kısa ve öz',
  Detailed: 'Ayrıntılı',
  'Ultron calls you': 'Ultron’un sana hitabı',
  sir: 'efendim',
  'Created by (stays on this PC)': 'Yapan kişi (bu bilgisayarda kalır)',
  'Your name': 'Adın',
  'Pause before Ultron answers': 'Cevaptan önceki bekleme',
  '{s} s': '{s} sn',
  'Interrupt Ultron by talking over it (best with headphones)': 'Konuşarak Ultron’un sözünü kes (kulaklıkla en iyisi)',
  'Mic sensitivity': 'Mikrofon hassasiyeti',
  'Noisy room': 'Gürültülü oda',
  Low: 'Düşük',
  Normal: 'Normal',
  High: 'Yüksek',
  'Quiet room': 'Sessiz oda',
  'Hands-free (start listening automatically without pressing Space)':
    'Eller serbest (Boşluk tuşuna basmadan kendiliğinden dinler)',
  'Say “Ultron” to start (follow-ups within 30 s don’t need it)':
    'Başlamak için “Ultron” de (30 sn içindeki devam soruları için gerekmez)',
  'Your voice': 'Sesin',
  'Record my voice': 'Sesimi kaydet',
  'Reset my voice and start fresh': 'Sesimi sıfırla ve baştan başla',
  'Owner lock': 'Sahip kilidi',
  'Lock this Ultron to me': 'Bu Ultron’u bana kilitle',
  'On, only this window can change or restart Ultron. A copied build has no key, so it can’t claim to be yours. Off, Ultron runs open for anyone.':
    'Açıkken Ultron’u yalnızca bu pencere değiştirebilir veya yeniden başlatabilir. Kopyalanan bir sürümde anahtar olmadığı için senin olduğunu iddia edemez. Kapalıyken Ultron herkese açık çalışır.',
  Phone: 'Telefon',
  'Pair my phone': 'Telefonumu eşleştir',
  'On the phone: Ultron, Settings, Scan the QR code. The phone also gets your AI keys (nothing else), so keep this code to yourself.':
    'Telefonda: Ultron, Settings, Scan the QR code. Telefon yapay zekâ anahtarlarını da alır (başka bir şey almaz), bu yüzden kodu kimseyle paylaşma.',
  'PC address:': 'Bilgisayar adresi:',
  'install Tailscale, sign in, then press Pair again': 'Tailscale’i kur, giriş yap, sonra yeniden eşleştir',
  'Pairing key:': 'Eşleştirme anahtarı:',
  'Once, in a terminal on this PC:': 'Bir kez, bu bilgisayardaki terminalde:',
  'Unpair all phones': 'Tüm telefonların eşleşmesini kaldır',
  Supporter: 'Destekçi',
  '♥ Thank you, {who}. New features reach you first.': '♥ Teşekkürler, {who}. Yeni özellikler önce sana gelir.',
  '♥ Thank you, {who}. New features reach you first, until {date}.':
    '♥ Teşekkürler, {who}. Yeni özellikler {date} tarihine kadar önce sana gelir.',
  'Supporter key': 'Destekçi anahtarı',
  'Add key': 'Anahtarı ekle',
  'Supporters get new features about six weeks before everyone else. Everything else stays free.':
    'Destekçiler yeni özellikleri herkesten yaklaşık altı hafta önce alır. Geri kalan her şey ücretsiz kalır.',
  'Replay the setup tour': 'Tanıtım turunu yeniden oynat',
  'Reset to defaults': 'Varsayılanlara dön (dil İngilizce olur)',
  'Support Ultron ♥': 'Ultron’u destekle ♥',

  // setup tour
  Welcome: 'Hoş geldin',
  Talking: 'Konuşma',
  'What I can do': 'Neler yapabilirim',
  'Your screen': 'Ekranın',
  Ready: 'Hazır',
  'Setup: {name}': 'Kurulum: {name}',
  'Step {n} of {total} · {name}': 'Adım {n} / {total} · {name}',
  'I’m Ultron': 'Ben Ultron',
  'Your assistant on this PC. I answer questions, run your PC, read your mail, set reminders and check on your system, all by voice.':
    'Bu bilgisayardaki asistanınım. Soruları cevaplar, bilgisayarını kullanır, e-postalarını okur, hatırlatıcı kurar ve sistemini kontrol ederim. Hepsi sesle.',
  'This quick setup shows you around and learns your voice, so I only take orders from you. It takes about a minute.':
    'Bu kısa kurulum sana etrafı gösterir ve sesini öğrenir, böylece yalnızca senden emir alırım. Yaklaşık bir dakika sürer.',
  'Talking to me': 'Benimle konuşmak',
  'Start with **“Ultron”**, then ask. For a minute after I answer, just keep talking.':
    'Önce **“Ultron”** de, sonra sor. Cevabımdan sonra bir süre adımı söylemeden devam edebilirsin.',
  'Press [[Space]], click the orb, or toggle **Hands-free** to listen without pressing a button.':
    '[[Boşluk]] tuşuna bas, küreye tıkla veya tuşa basmadan dinlemem için **Eller serbest**’i aç.',
  'Talk over me, or say **“stop”**, to cut me off.': 'Beni susturmak için üstüme konuş veya **“dur”** de.',
  'Prefer typing? Use the box at the bottom.': 'Yazmayı mı tercih edersin? Alttaki kutuyu kullan.',
  'Anything that sends, deletes, pays or posts waits for your **“yes”**.':
    'Gönderme, silme, ödeme veya paylaşma işlemleri senin **“evet”** demeni bekler.',
  Everyday: 'Günlük işler',
  'Weather, web search, news, reminders, your Google Calendar, a morning brief':
    'Hava durumu, web araması, haberler, hatırlatıcılar, Google Takvim, sabah özeti',
  '“Ultron, remind me at 6 to call mom”': '“Ultron, saat 6’da annemi aramamı hatırlat”',
  Mail: 'E-posta',
  'Reads your unread Gmail and drafts replies; nothing is sent until you say yes':
    'Okunmamış Gmail iletilerini okur, cevap taslağı hazırlar; sen evet demeden hiçbir şey gönderilmez',
  '“Ultron, any new email?”': '“Ultron, yeni e-posta var mı?”',
  'Your PC': 'Bilgisayarın',
  'Opens and closes apps and sites, finds and moves files, music and volume, brightness, lock, sleep, startup apps, clean temp files':
    'Uygulama ve siteleri açıp kapatır, dosya bulup taşır; müzik, ses, parlaklık, kilit, uyku, başlangıç uygulamaları, geçici dosya temizliği',
  '“Ultron, open Spotify and turn the volume up”': '“Ultron, Spotify’ı aç ve sesi yükselt”',
  'Screen and browser': 'Ekran ve tarayıcı',
  'Reads what is on your screen, drives a browser (open, click, type, read pages)':
    'Ekranındakini okur, tarayıcıyı kullanır (açar, tıklar, yazar, sayfaları okur)',
  '“Ultron, what is on my screen?”': '“Ultron, ekranımda ne var?”',
  'Live CPU, memory, graphics and app usage; a full system check scored in percent':
    'Anlık işlemci, bellek, ekran kartı ve uygulama kullanımı; yüzdeyle puanlanan tam sistem kontrolü',
  '“Ultron, system check please”': '“Ultron, sistemi kontrol et”',
  Memory: 'Hafıza',
  'Remembers facts you tell it, recalls or forgets them': 'Söylediklerini aklında tutar, hatırlar veya unutur',
  '“Ultron, remember I live in Pune”': '“Ultron, Berlin’de yaşadığımı unutma”',
  Itself: 'Kendisi',
  'Runs its own regression tests, checks the health of your PC, and restarts itself':
    'Kendi testlerini çalıştırır, bilgisayarının durumunu kontrol eder, kendini yeniden başlatır',
  '“Ultron, run a self test”': '“Ultron, kendini test et”',
  Security: 'Güvenlik',
  'Bug-bounty recon on programs you are authorized for, with findings and a report':
    'Yetkili olduğun programlarda hata avı keşfi, bulgular ve rapor',
  '“Ultron, start a bug bounty on example.com”': '“Ultron, example.com için hata avı başlat”',
  'Answers only your voice once it has learned it. Reset it any time in Settings':
    'Sesini öğrendikten sonra yalnızca sana cevap verir. Ayarlar’dan istediğin zaman sıfırlayabilirsin',
  '“Ultron, learn my voice” · “forget my voice”': '“Ultron, sesimi öğren”',
  '**Left:** the transcript of what we said.': '**Solda:** konuştuklarımızın yazılı hâli.',
  '**Right:** System (CPU, memory, graphics, brain speed), Now (what I’m doing) and Self test.':
    '**Sağda:** Sistem (işlemci, bellek, ekran kartı, cevap hızı), Şimdi (ne yaptığım) ve Kendi testi.',
  'Click a card’s title to fold it away.': 'Bir kartı katlamak için başlığına tıkla.',
  '**Top right:** everything I did, and Settings. Settings can reset your voice and replay this tour.':
    '**Sağ üstte:** yaptığım her şey ve Ayarlar. Ayarlar’dan sesini sıfırlayabilir, bu turu yeniden oynatabilirsin.',
  'You’re set': 'Hazırsın',
  'Try saying:': 'Şunları dene:',
  '“Ultron, what’s the weather?”': '“Ultron, hava nasıl?”',
  '“Ultron, system check please.”': '“Ultron, sistemi kontrol et.”',
  '“Ultron, remind me in ten minutes to stretch.”': '“Ultron, on dakika sonra esnememi hatırlat.”',
  'Press [[Space]] or turn on **Hands-free** below the orb to start listening.':
    'Dinlemeye başlamam için [[Boşluk]] tuşuna bas veya kürenin altındaki **Eller serbest**’i aç.',
  Later: 'Sonra',
  'Skip setup': 'Kurulumu geç',
  Back: 'Geri',
  Finish: 'Bitir',
  Next: 'İleri',

  // voice setup
  'That was too short. Press record, read the whole sentence, then stop.':
    'Çok kısa oldu. Kayda bas, cümlenin tamamını oku, sonra durdur.',
  'Microphone unavailable: {why}': 'Mikrofon kullanılamıyor: {why}',
  'Learning your voice…': 'Sesin öğreniliyor…',
  'Done. From now on I only take orders from your voice.': 'Tamam. Artık yalnızca senin sesinden emir alıyorum.',
  'Couldn’t save it: {why}': 'Kaydedilemedi: {why}',
  'Forgotten. I answer any voice until you record again.': 'Unuttum. Yeniden kaydedene kadar her sese cevap veririm.',
  'I already know your voice. Record again to replace it.': 'Sesini zaten tanıyorum. Değiştirmek için yeniden kaydet.',
  'Read each sentence out loud in your normal voice. I use them to tell you apart from my own voice, videos and other people.':
    'Her cümleyi normal sesinle yüksek sesle oku. Seni kendi sesimden, videolardan ve başkalarından ayırmak için kullanırım. Cümleler İngilizcedir.',
  'Stop recording': 'Kaydı durdur',
  'Record again': 'Yeniden kaydet',
  Record: 'Kaydet',
  '● Recording {s} s · click to stop': '● Kaydediliyor {s} sn · durdurmak için tıkla',
  'Save as my voice': 'Benim sesim olarak kaydet',
  'Reset my voice': 'Sesimi sıfırla',
};

/** `en` in the window's language, with {name} placeholders filled in. */
export function tx(en: string, vars: Record<string, string | number> = {}): string {
  const text = (turkish && TR[en]) || en;
  return text.replace(/\{(\w+)\}/g, (whole, name: string) => (name in vars ? String(vars[name]) : whole));
}

/** System lines keep their English text (voiceCheck recognises them by it); only what is shown changes. */
export function txNote(text: string): string {
  if (!turkish) return text;
  return text
    .replace(/^Ignored “([\s\S]*)” \(not your voice\)\.$/, '“$1” yok sayıldı (senin sesin değil).')
    .replace(
      /^Didn't act on “([\s\S]*)”: too short[\s\S]*$/,
      '“$1” uygulanmadı: sen olduğunu anlamak için çok kısa. “Evet, lütfen, Ultron” gibi biraz daha uzun söyle veya yaz.',
    );
}
