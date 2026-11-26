import base64
import os
import re
import json
import urllib.request
import urllib.parse


# -------------------- Renk --------------------
C = {
    'r': '\033[0m', 'b': '\033[1m', 'dim': '\033[2m',
    'c': '\033[36m', 'g': '\033[32m', 'y': '\033[33m',
    'e': '\033[31m', 'm': '\033[35m', 'w': '\033[97m',
}

if os.name == 'nt':
    os.system('')


def c(text, *stil):
    return ''.join(C[s] for s in stil) + str(text) + C['r']


LBL = 14


def satir(etiket, deger, renk='w'):
    print(f"  {c(etiket.ljust(LBL), 'dim')}{c(deger, renk)}")


def bolum(baslik):
    print()
    cizgi = '─' * (46 - len(baslik))
    print(f"  {c('── ' + baslik + ' ' + cizgi, 'c')}")


# -------------------- Yardımcılar --------------------
def id_temizle(ham):
    if not ham:
        return ""
    return re.sub(r'\D', '', re.sub(r'[<@!>]', '', ham).strip())


def decode_email(email_str):
    if not email_str or '@' in email_str:
        return email_str
    try:
        padded = email_str + '=' * (-len(email_str) % 4)
        decoded = base64.b64decode(padded, validate=True).decode('utf-8')
        if '@' in decoded and '.' in decoded:
            return decoded
    except Exception:
        pass
    return email_str


def yerel_ip(ip):
    if not ip:
        return True
    if ip.startswith(('127.', '192.168.', '10.', '169.254.', '0.')):
        return True
    if ip.startswith('172.'):
        try:
            if 16 <= int(ip.split('.')[1]) <= 31:
                return True
        except Exception:
            pass
    if ip in ('::1',) or ip.startswith(('fc', 'fd', 'fe80:')):
        return True
    return False


# -------------------- E-posta analizi --------------------
def email_analiz(email):
    sonuc = {}
    if not email or '@' not in email:
        return sonuc

    sonuc['gecerli'] = bool(re.match(
        r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', email))

    try:
        domain = email.split('@')[1].lower()
    except Exception:
        return sonuc
    sonuc['domain'] = domain

    ucretsiz = {
        'gmail.com': 'Gmail', 'googlemail.com': 'Gmail',
        'outlook.com': 'Outlook', 'hotmail.com': 'Outlook',
        'live.com': 'Outlook', 'yahoo.com': 'Yahoo',
        'yandex.com': 'Yandex', 'yandex.com.tr': 'Yandex',
        'protonmail.com': 'Proton', 'icloud.com': 'iCloud',
        'mail.com': 'Mail.com', 'gmx.com': 'GMX', 'aol.com': 'AOL',
    }
    sonuc['saglayici'] = ucretsiz.get(domain)
    sonuc['ucretsiz'] = domain in ucretsiz

    try:
        url = f"https://disposable.debounce.com/?email={urllib.parse.quote(email)}"
        req = urllib.request.Request(url, headers={'User-Agent': 'SoCruel/1.0'})
        with urllib.request.urlopen(req, timeout=4) as r:
            data = json.loads(r.read().decode())
            sonuc['disposable'] = data.get('disposable')
    except Exception:
        sonuc['disposable'] = None

    try:
        url = f"https://dns.google/resolve?name={domain}&type=MX"
        req = urllib.request.Request(url, headers={'User-Agent': 'SoCruel/1.0'})
        with urllib.request.urlopen(req, timeout=4) as r:
            data = json.loads(r.read().decode())
            mx = [a['data'] for a in data.get('Answer', []) if a.get('type') == 15]
            sonuc['mx'] = mx
    except Exception:
        sonuc['mx'] = []

    return sonuc


# -------------------- IP konum --------------------
def ip_konum(ip):
    if not ip or ip in ('1', 'Bulunamadı') or yerel_ip(ip):
        return None

    denemeler = [
        (f"https://ipwho.is/{ip}", lambda d: {
            'sehir': d.get('city', 'Bilinmiyor'),
            'bolge': d.get('region', ''),
            'ulke': d.get('country', 'Bilinmiyor'),
            'isp': d.get('connection', {}).get('isp', 'Bilinmiyor'),
            'ok': d.get('success', False),
        }),
        (f"https://ipapi.co/{ip}/json/", lambda d: {
            'sehir': d.get('city', 'Bilinmiyor'),
            'bolge': d.get('region', ''),
            'ulke': d.get('country_name', 'Bilinmiyor'),
            'isp': d.get('org', 'Bilinmiyor'),
            'ok': not d.get('error'),
        }),
        (f"https://ipinfo.io/{ip}/json", lambda d: {
            'sehir': d.get('city', 'Bilinmiyor'),
            'bolge': d.get('region', ''),
            'ulke': d.get('country', 'Bilinmiyor'),
            'isp': d.get('org', 'Bilinmiyor'),
            'ok': not d.get('error'),
        }),
    ]

    for url, parser in denemeler:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'SoCruel/1.0'})
            with urllib.request.urlopen(req, timeout=4) as r:
                d = parser(json.loads(r.read().decode()))
                if d.get('ok'):
                    d.pop('ok')
                    return d
        except Exception:
            continue
    return None


# -------------------- Ana sorgu --------------------
def arama(aranan_id, dosya='data.sql'):
    if not os.path.exists(dosya):
        print(c(f"\n  [!] '{dosya}' bulunamadı.\n", 'e'))
        return

    bulundu = False
    with open(dosya, 'r', encoding='utf-8', errors='replace') as f:
        for satir_ in f:
            if str(aranan_id) not in satir_:
                continue
            m = re.search(r'\((\d+),\s*\'([^\']+)\'', satir_)
            if not m or m.group(1) != str(aranan_id):
                continue

            email = decode_email(m.group(2))
            ip = "Bulunamadı"
            for aday in re.findall(r"'([0-9a-fA-F\.\:]+)'", satir_):
                if ("." in aday or ":" in aday) and len(aday) > 6 \
                        and "@" not in aday and aday != "1":
                    ip = aday
                    break

            bulundu = True
            sonuc_yazdir(m.group(1), email, ip)
            break

    if not bulundu:
        print()
        print(f"  {c('╭' + '─' * 46 + '╮', 'e')}")
        print(f"  {c('│', 'e')}  {c('KAYIT BULUNAMADI', 'e', 'b').ljust(55)} {c('│', 'e')}")
        print(f"  {c('╰' + '─' * 46 + '╯', 'e')}")
        print(f"\n  {c('·', 'dim')} '{aranan_id}' için sonuç yok.\n")


def sonuc_yazdir(discord_id, email, ip):
    print()
    print(f"  {c('╭' + '─' * 46 + '╮', 'c')}")
    baslik = '  SO CRUEL · SORGU SONUCU  '
    print(f"  {c('│', 'c')}{c(baslik.center(46), 'c', 'b')}{c('│', 'c')}")
    print(f"  {c('╰' + '─' * 46 + '╯', 'c')}")

    bolum('Hesap')
    satir('Discord ID', discord_id)
    satir('E-posta', email)
    satir('IP Adresi', ip, 'y' if ip == 'Bulunamadı' else 'w')

    if email and '@' in email:
        analiz = email_analiz(email)
        if analiz:
            bolum('E-posta Analizi')
            satir('Sözdizimi',
                  'Geçerli' if analiz.get('gecerli') else 'Geçersiz',
                  'g' if analiz.get('gecerli') else 'e')
            if analiz.get('domain'):
                satir('Domain', analiz['domain'])
            if analiz.get('saglayici'):
                satir('Sağlayıcı', f"{analiz['saglayici']} (ücretsiz)", 'g')
            elif analiz.get('ucretsiz') is False:
                satir('Sağlayıcı', 'Kurumsal / Özel', 'm')
            if analiz.get('disposable') is True:
                satir('Disposable', 'Evet · tek kullanımlık', 'e')
            elif analiz.get('disposable') is False:
                satir('Disposable', 'Hayır', 'g')
            if analiz.get('mx'):
                satir('MX', analiz['mx'][0])

    if ip != 'Bulunamadı':
        bolum('Ağ')
        konum = ip_konum(ip)
        if konum:
            yer = ' / '.join(dict.fromkeys(
                p for p in (konum.get('sehir'), konum.get('bolge')) if p and p != 'Bilinmiyor'))
            if yer:
                satir('Şehir / İlçe', yer)
            satir('Ülke', konum.get('ulke', 'Bilinmiyor'))
            satir('Servis', konum.get('isp', 'Bilinmiyor'))
        else:
            satir('Konum', 'Bilgi alınamadı', 'y')

    print()


def banner():
    print()
    print(f"  {c('╔' + '═' * 46 + '╗', 'm')}")
    print(f"  {c('║', 'm')}{c('  SO CRUEL'.ljust(46), 'm', 'b')}{c('║', 'm')}")
    print(f"  {c('║', 'm')}{c('  Discord ID & IP Sorgulama'.ljust(46), 'm')}{c('║', 'm')}")
    print(f"  {c('╚' + '═' * 46 + '╝', 'm')}")


if __name__ == '__main__':
    banner()
    while True:
        try:
            ham = input(f"\n  {c('›', 'c')} Discord ID (q = çıkış): ").strip()
            if ham.lower() == 'q':
                print(f"\n  {c('·', 'dim')} Programdan çıkılıyor.\n")
                break
            hedef = id_temizle(ham)
            if not hedef:
                print(f"  {c('!', 'e')} Geçerli bir ID girmediniz.")
                continue
            arama(hedef)
        except KeyboardInterrupt:
            print(f"\n\n  {c('·', 'dim')} Sonlandırıldı.\n")
            break