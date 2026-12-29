#!/bin/bash
# Virtual telefonda ilovani sinash: o'rnatish, ishga tushirish, asosiy ekranlarni bosib ko'rish, skrinshotlar.
# Internet o'chiriladi: ilova o'z ichidagi baza bilan ishlaydi, haqiqiy serverga hech narsa yozilmaydi.
set -u
PKG=uz.turfa.narx
U="python3 scripts/ui.py"
FAIL=0
step() { echo "::group::$1"; }
end() { echo "::endgroup::"; }
check() { "$@" || { echo "::error::QADAM XATO: $*"; FAIL=1; }; }

adb wait-for-device
# Tizim to'liq yuklanguncha kutish (aks holda "System UI isn't responding" oynasi chiqadi)
for i in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = "1" ] && break; sleep 3; done
sleep 25
dismiss() { for i in 1 2 3; do $U tap "Wait" >/dev/null 2>&1 || break; sleep 2; done; }
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb install -r app/build/outputs/apk/debug/app-debug.apk || exit 1

# Sinov uchun kirish kodi (internet yo'q — server tekshirmaydi), egasi huquqi bilan
NOW=$(date +%s000)
cat > /tmp/xodim.xml <<X
<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="code">12345678</string>
    <string name="name">Sinov</string>
    <boolean name="owner" value="true" />
    <long name="ok" value="$NOW" />
</map>
X
adb push /tmp/xodim.xml /data/local/tmp/xodim.xml
adb shell chmod 644 /data/local/tmp/xodim.xml
adb shell run-as $PKG mkdir -p shared_prefs
adb shell run-as $PKG cp /data/local/tmp/xodim.xml shared_prefs/xodim.xml
adb shell svc wifi disable; adb shell svc data disable
adb logcat -c

step "1. Bosh ekran"
dismiss
adb shell am start -n $PKG/.MainActivity; sleep 8
dismiss
$U shot 01-bosh-ekran
for t in "Rasm bilan topish" "Kod yoki nom yozing" "Sevimlilar" "Katalog" "Kod chiqarish" "Yana"; do check $U has "$t"; done
end

step "2. Raqamli klaviatura va qidiruv"
check $U tap "Kod yoki nom"; sleep 1
for k in "Raqam 3" "Raqam 1" "Chiziqcha" "Raqam 1" "Raqam 0"; do check $U tap "$k"; done
$U shot 02-raqamli-klaviatura
check $U has "31-10"
check $U tap "Harf bilan"; sleep 2
$U shot 02b-harfli-klaviatura
adb shell input keyevent 111; sleep 1
check $U tap "Tozalash"
adb shell input text "shisha%svaza"; sleep 2
adb shell input keyevent 111; sleep 1
$U shot 02c-qidiruv-natija
check $U has "Kod chiqarish ro'yxatiga"
check $U tap "Arzoni oldin"
$U shot 02d-arzoni-oldin
check $U has "Arzoni oldin, yoqilgan"
check $U tap "Arzoni oldin"
end

step "3. Tovar ekrani"
check $U tap "Bor · "; sleep 2
$U shot 03-tovar
check $U has "Kod chiqarishga"
check $U has "Mijozga"
check $U tap "Boshqa amallar"
$U shot 03b-tovar-amallari
check $U has "📍 Joyini"
adb shell input keyevent 4; sleep 1
end

step "4. Kassaga va kodga qo'shish"
check $U tap "Kassaga"
check $U has "Kassada 1"
check $U tap "Kod chiqarishga"; sleep 1
$U shot 04-kodga-nechta
check $U tap "Qo'shish"; sleep 2
$U has "Mijozga" >/dev/null 2>&1 || adb shell input keyevent 4; sleep 1   # rasmga olish taklifi chiqqan bo'lsa yopiladi
check $U tap "Orqaga"; sleep 1
check $U has "🧮 Hisob:"
end

step "5. Kassa ekrani"
check $U tap "🧮 Hisob:"
$U shot 05-kassa
check $U has "Billz'ga qoralama"
check $U tap "OPTOM narx"
$U shot 05b-kassa-optom
check $U tap "← Orqaga"
check $U tap "Bosh ekran"
$U shot 05c-bosh-ekran-kassa
check $U has "Kassa, 1 dona"
end

step "5b. Kod chiqarish"
check $U tap "Kod chiqarish"; sleep 1
$U shot 05d-kod-chiqarish
check $U has "Rahbarga yuborish"
check $U has "1 xil tovar, jami 1 ta kod"
check $U tap "+"
$U shot 05e-kod-ikkita
check $U has "1 xil tovar, jami 2 ta kod"
check $U tap "Orqaga"
end

step "6. Kategoriya chipi"
check $U tap "Kod yoki nom"; sleep 1
adb shell input keyevent 111; sleep 1
check $U tap "Kod yoki nom"; sleep 1
check $U tap "🏺 Vazalar"
$U shot 06-kategoriya-chip
check $U has "🏺 Vazalar"
check $U tap "Bosh ekran"
end

step "7. Yana ekrani va kategoriya menyusi"
check $U tap "Yana"
$U shot 07-yana
for t in "Kategoriyalar" "Polkalar" "Puliga mos" "Ko'p sotiladi" "Yangi kelgan"; do check $U has "$t"; done
check $U tap "Kategoriyalar"
$U shot 07b-kategoriya-menyu
adb shell input keyevent 4; sleep 1
end

step "8. Polka"
check $U tap "Yana"
check $U tap "Polkalar"
$U shot 08-polka-menyu
check $U has "📍 Polkaga tovar joylash"
check $U tap "📍 Polkaga tovar joylash"
check $U tap "Masalan: 7-2"
adb shell input text "7-2"; sleep 1
check $U tap "OK"
$U shot 09-polkaga-joylash
check $U has "📍 7-polka, 2-etaj"
adb shell input text "vaza"; sleep 2
adb shell input keyevent 111; sleep 1
$U shot 10-joylash-qidiruv
check $U has "ga qo'yish"
end

step "9. Joylashni tugatish"
check $U tap "📍 7-polka, 2-etaj ga joylash"
$U shot 11-joylash-menyu
check $U tap "✅ Tugatish"
check $U tap "Bosh ekran"
end

step "10. Sevimlilar, rasmi yo'qlar, narx, yangi kelgan"
check $U tap "Sevimlilar"
$U shot 12-sevimlilar
check $U has "⭐ Sevimlilar"
check $U tap "Bosh ekran"
check $U tap "Yana"; check $U tap "Rasmi yo'qlar"
$U shot 13-rasmi-yoqlar
check $U has "🚫 Rasmi yo'q"
check $U tap "Bosh ekran"
check $U tap "Yana"; check $U tap "Puliga mos"
check $U tap "💰 100 – 200 ming"
$U shot 19-narx-natija
check $U has "100 – 200 ming so"
check $U tap "Bosh ekran"
check $U tap "Yana"; check $U tap "Yangi kelgan"
$U shot 20-yangi-kelgan
check $U tap "Bosh ekran"
check $U tap "Kod yoki nom"; sleep 1
adb shell input text "30000"; sleep 2
$U shot 21-narx-bilan-qidiruv
check $U has "Optom narxi 30"
check $U tap "Bosh ekran"
end

step "11c. Bir kodli tovarlarni turi bo'yicha ajratish"
check $U tap "Kod yoki nom"; sleep 1
adb shell input text "31-10"; sleep 2; adb shell input keyevent 111; sleep 1
$U shot 22-kod-turlari
check $U has "Turi: Hammasi"
check $U tap "Turi: 🥂 Bakal"
$U shot 23-kod-faqat-bakal
check $U has "Turi: 🥂 Bakal, 1 ta, tanlangan"
check $U has "bakal 25-7-31-10"
if $U has "Iplar 31-10" >/dev/null 2>&1; then echo "::error::Bakal tanlangan, lekin boshqa tur ham ko'rinyapti"; FAIL=1; fi
check $U tap "Turi: Hammasi"
check $U has "Turi: Hammasi, 7 ta, tanlangan"
check $U tap "Bosh ekran"
end

step "11d. Telegram katalogi"
adb shell am force-stop $PKG
# Google xizmatlari internet yonganda o'zini yangilab, ochiq ilovalarni ham yopib yuboradi — avval ilovasiz yangilanib olsin
adb shell pm disable-user --user 0 com.android.vending >/dev/null
adb shell svc wifi enable; adb shell svc data enable; sleep 100
adb shell svc wifi disable; adb shell svc data disable; sleep 4
adb shell am start -n $PKG/.MainActivity; sleep 6; dismiss
check $U tap "Katalog"; sleep 4
$U shot 25-katalog-internetsiz
check $U has "Katalog ochilmadi"
# Faqat o'qiladigan ochiq sayt: internet shu qadam uchun yoqiladi (ilova allaqachon ochiq, serverga yozilmaydi)
adb shell svc wifi enable; adb shell svc data enable; sleep 12
check $U tap "Katalog ochilmadi"; sleep 15
$U shot 26-katalog-ochildi
check $U has "Bakallar"
check $U tap "Narxlarga qaytish"
check $U tap "Kod yoki nom"; sleep 1
adb shell input text "26-4-25-5"; sleep 2; adb shell input keyevent 111
$U shot 27-katalogdagi-tovar
check $U tap "Antistress"; sleep 2
$U shot 27b-tovar
check $U tap "Boshqa amallar"
check $U has "📖 Katalogda"
check $U tap "📖 Katalogda"; sleep 15
$U shot 28-tovar-katalogda
check $U has "Kanaldagi postni"
check $U tap "Narxlarga qaytish"
check $U tap "Orqaga"
adb shell svc wifi disable; adb shell svc data disable
end

step "12. Oddiy xodim: kategoriya/polka o'zgartirish yashirin"
sed -i 's/<boolean name="owner" value="true" \/>/<boolean name="owner" value="false" \/>/' /tmp/xodim.xml
adb shell am force-stop $PKG
adb push /tmp/xodim.xml /data/local/tmp/xodim.xml; adb shell chmod 644 /data/local/tmp/xodim.xml
adb shell run-as $PKG cp /data/local/tmp/xodim.xml shared_prefs/xodim.xml
adb shell am start -n $PKG/.MainActivity; sleep 6; dismiss
check $U tap "Kod yoki nom"; sleep 1
adb shell input text "vaza"; sleep 2; adb shell input keyevent 111; sleep 1
if $U has "Bor · " >/dev/null 2>&1; then echo "::error::Sotuvchiga qoldiq soni ko'rinyapti (ro'yxat)"; FAIL=1; fi
check $U tap "optom "; sleep 2
$U shot 15-xodim-tovar
if $U has "Polkaga" >/dev/null 2>&1; then echo "::error::Xodimda polka"; FAIL=1; fi
check $U tap "Boshqa amallar"
$U shot 15b-xodim-tovar-amallari
check $U has "📸 Rasmini"
if $U has "🗂 Kategoriyasini" >/dev/null 2>&1; then echo "::error::Xodimda kategoriya o'zgartirish ko'rinyapti"; FAIL=1; fi
if $U has "📍 Joyini" >/dev/null 2>&1; then echo "::error::Xodimda polka o'zgartirish ko'rinyapti"; FAIL=1; fi
adb shell input keyevent 4; sleep 1
check $U tap "Orqaga"
check $U tap "Bosh ekran"
check $U tap "Yana"; check $U tap "Polkalar"
$U shot 16-xodim-polka-menyu
if $U has "📍 Polkaga tovar joylash" >/dev/null 2>&1; then echo "::error::Xodimda polkaga joylash ko'rinyapti"; FAIL=1; fi
adb shell input keyevent 4; sleep 1
end

step "13. Ilova yiqilmadimi (crash)"
adb logcat -d > ui-shots/logcat.txt
if grep -E "FATAL EXCEPTION|AndroidRuntime: (java|kotlin)" ui-shots/logcat.txt; then
  echo "::error::Ilova yiqildi (crash) — logcat.txt ga qarang"; FAIL=1
else
  echo "✅ Crash yo'q"
fi
adb shell pidof $PKG >/dev/null && echo "✅ Ilova ishlab turibdi" || { echo "::error::Ilova yopilib qolgan"; FAIL=1; }
end
exit $FAIL
