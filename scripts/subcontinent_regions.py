"""Hand-defined region taxonomy for the Indian subcontinent (my own definition; aliases are place names used to locate owners).
Fields per region: id, name, country, culture_group, dict_langs (languages with a lexicon in our world_lexicon: hi ur bn mr gu pa ne si sa ta te kn ml or as sd ps ks kok dv sat mni mag fa), other_langs (no lexicon yet), aliases.
assign(text, country) -> region id or None: longest alias match inside the given country, word-bounded, lowercase."""
import re
# (id, name, country, culture_group, dict_langs, other_langs, aliases)
R = [
 ('IN-AP','Andhra Pradesh','IN','Telugu','te','', 'andhra pradesh;visakhapatnam;vizag;vijayawada;guntur;tirupati;amaravati;nellore;kakinada;rajahmundry;anantapur;kurnool'),
 ('IN-TG','Telangana','IN','Telugu','te;ur','', 'telangana;hyderabad;secunderabad;warangal;karimnagar;nizamabad;medchal;shamshabad;gachibowli;madhapur;kukatpally'),
 ('IN-TN','Tamil Nadu','IN','Tamil','ta','', 'tamil nadu;tamilnadu;chennai;madras;coimbatore;madurai;tiruchirappalli;trichy;salem;tiruppur;erode;vellore;hosur;sivakasi;chengalpattu;kancheepuram;chengalpet;sriperumbudur;thoothukudi;tuticorin;kanchipuram;ambattur;guindy;thanjavur'),
 ('IN-PY','Puducherry','IN','Tamil','ta','', 'puducherry;pondicherry;karaikal'),
 ('IN-KL','Kerala','IN','Malayali','ml','', 'kerala;cochin;kochi;thiruvananthapuram;trivandrum;kozhikode;calicut;thrissur;kollam;kottayam;ernakulam;palakkad;kannur;malappuram;aluva;angamaly;alappuzha'),
 ('IN-LD','Lakshadweep','IN','Malayali','ml','', 'lakshadweep;kavaratti'),
 ('IN-KA','Karnataka','IN','Kannada','kn','', 'karnataka;banglore;bangalor;bengalooru;bangalore;bengaluru;mysore;mysuru;mangalore;mangaluru;hubli;belgaum;belagavi;dharwad;udupi;tumkur;davangere'),
 ('IN-MH','Maharashtra','IN','Marathi-Konkani','mr','', 'maharashtra;mumbai;bombay;pune;nagpur;nashik;thane;aurangabad;navi mumbai;kolhapur;solapur;andheri;vasai;bhiwandi;pimpri;chinchwad;ahmednagar;sangli'),
 ('IN-GA','Goa','IN','Marathi-Konkani','kok;mr','', 'goa;panaji;panjim;margao;vasco da gama;mapusa'),
 ('IN-GJ','Gujarat','IN','Gujarati','gu','', 'gujarat;ahmedabad;surat;vadodara;baroda;rajkot;gandhinagar;bhavnagar;jamnagar;morbi;vapi;anand;ankleshwar;mehsana;kutch;bhuj'),
 ('IN-DD','Dadra, Daman & Diu','IN','Gujarati','gu','', 'daman;diu;silvassa;dadra'),
 ('IN-RJ','Rajasthan','IN','Hindi heartland','hi','', 'rajasthan;jaipur;jodhpur;udaipur;kota;bikaner;ajmer;alwar;bhilwara;sikar'),
 ('IN-DL','Delhi','IN','Hindi heartland','hi;pa;ur','', 'new delhi;delhi;okhla;janakpuri;karol bagh;rohini;dwarka;nehru place;connaught place'),
 ('IN-UP','Uttar Pradesh','IN','Hindi heartland','hi;ur','', 'uttar pradesh;lucknow;kanpur;noida;greater noida;ghaziabad;agra;varanasi;meerut;allahabad;prayagraj;bareilly;aligarh;moradabad;gorakhpur;saharanpur;mathura;firozabad'),
 ('IN-HR','Haryana','IN','Hindi heartland','hi;pa','', 'haryana;gurgaon;gurugram;faridabad;panipat;ambala;sonipat;rohtak;hisar;karnal;bahadurgarh;manesar;yamunanagar'),
 ('IN-HP','Himachal Pradesh','IN','Hindi heartland','hi','', 'himachal;shimla;solan;baddi;dharamshala;kullu;manali;paonta'),
 ('IN-UK','Uttarakhand','IN','Hindi heartland','hi','', 'uttarakhand;dehradun;haridwar;roorkee;rudrapur;haldwani;uttaranchal'),
 ('IN-MP','Madhya Pradesh','IN','Hindi heartland','hi','', 'madhya pradesh;bhopal;indore;gwalior;jabalpur;ujjain;ratlam'),
 ('IN-CG','Chhattisgarh','IN','Hindi heartland','hi','', 'chhattisgarh;raipur;bilaspur;durg;bhilai;korba'),
 ('IN-BR','Bihar','IN','Hindi heartland','hi;mag','', 'bihar;patna;gaya;muzaffarpur;bhagalpur;darbhanga'),
 ('IN-JH','Jharkhand','IN','Hindi heartland','hi;sat','', 'jharkhand;ranchi;jamshedpur;dhanbad;bokaro;hazaribagh'),
 ('IN-PB','Punjab (India)','IN','Punjabi','pa','', 'punjab;ludhiana;amritsar;jalandhar;patiala;mohali;bathinda;phagwara;zirakpur;batala'),
 ('IN-CH','Chandigarh','IN','Punjabi','pa;hi','', 'chandigarh;panchkula'),
 ('IN-JK','Jammu & Kashmir','IN','Kashmir & Ladakh','ks;ur','', 'jammu;kashmir;srinagar;baramulla'),
 ('IN-LA','Ladakh','IN','Kashmir & Ladakh','','lad', 'ladakh;leh;kargil'),
 ('IN-WB','West Bengal','IN','Bengali','bn','', 'west bengal;kolkata;calcutta;howrah;durgapur;siliguri;asansol;salt lake;kharagpur;haldia'),
 ('IN-TR','Tripura','IN','Bengali','bn','', 'tripura;agartala'),
 ('IN-OD','Odisha','IN','Odia','or','', 'odisha;orissa;bhubaneswar;cuttack;rourkela;berhampur;sambalpur;puri'),
 ('IN-AS','Assam','IN','Northeast','as','', 'assam;guwahati;dibrugarh;jorhat;silchar;tezpur'),
 ('IN-NE','Other Northeast','IN','Northeast','mni','', 'arunachal;itanagar;manipur;imphal;meghalaya;shillong;mizoram;aizawl;nagaland;kohima;dimapur'),
 ('IN-SK','Sikkim','IN','Northeast','ne','', 'sikkim;gangtok'),
 ('IN-AN','Andaman & Nicobar','IN','Island','','', 'andaman;nicobar;port blair'),
 ('PK-PB','Punjab (Pakistan)','PK','Punjabi','pa;ur','', 'lahore;faisalabad;rawalpindi;multan;gujranwala;sialkot;bahawalpur;sargodha;gujrat;punjab;sheikhupura;kasur;jhelum'),
 ('PK-SD','Sindh','PK','Sindhi-Baloch-Pashtun','sd;ur','', 'karachi;hyderabad;sukkur;larkana;sindh;nawabshah;mirpurkhas'),
 ('PK-KP','Khyber Pakhtunkhwa','PK','Sindhi-Baloch-Pashtun','ps;ur','', 'peshawar;mardan;abbottabad;swat;khyber;kohat;mansehra;pakhtunkhwa'),
 ('PK-BA','Balochistan','PK','Sindhi-Baloch-Pashtun','ur','bal', 'quetta;balochistan;gwadar;turbat'),
 ('PK-IS','Islamabad','PK','Punjabi','ur;pa','', 'islamabad'),
 ('PK-JK','Kashmir & Gilgit-Baltistan (PK)','PK','Kashmir & Ladakh','ur','', 'muzaffarabad;mirpur;gilgit;skardu;azad kashmir'),
 ('BD-DH','Dhaka','BD','Bengali','bn','', 'dhaka;dacca;gazipur;narayanganj;tangail;savar;mirpur;gulshan;banani;uttara'),
 ('BD-CG','Chattogram','BD','Bengali','bn','', 'chattogram;chittagong;comilla;cumilla;coxs bazar;feni'),
 ('BD-OT','Other Bangladesh','BD','Bengali','bn','', 'khulna;rajshahi;barishal;barisal;sylhet;rangpur;mymensingh;bogra;jessore;jashore'),
 ('LK-W','Western (Colombo)','LK','Sinhala','si','', 'colombo;gampaha;kalutara;dehiwala;mount lavinia;negombo;moratuwa;peliyagoda;kotte;maharagama;ja-ela;kandana'),
 ('LK-S','South, Central & other Sinhala','LK','Sinhala','si','', 'kandy;galle;matara;hambantota;kurunegala;anuradhapura;badulla;ratnapura;kegalle;nuwara eliya;matale;polonnaruwa'),
 ('LK-NE','Northern & Eastern (Tamil)','LK','Tamil','ta','', 'jaffna;trincomalee;batticaloa;vavuniya;kilinochchi;mannar;ampara'),
 ('NP','Nepal','NP','Nepali Himalaya','ne','', 'kathmandu;lalitpur;bhaktapur;pokhara;butwal;biratnagar;janakpur;bhairahawa;nepalgunj;nepal'),
 ('BT','Bhutan','BT','Nepali Himalaya','','dz', 'thimphu;paro;phuntsholing;bhutan'),
 ('MV','Maldives','MV','Island','dv','', 'male;maldives;addu'),
 ('AF','Afghanistan','AF','Sindhi-Baloch-Pashtun','ps;fa','', 'kabul;kandahar;herat;mazar;afghanistan'),
]
COUNTRY_DEFAULT = {'NP': 'NP', 'BT': 'BT', 'MV': 'MV', 'AF': 'AF'}   # single-region countries
TAX = [dict(region_id=r[0], region=r[1], country=r[2], culture_group=r[3], dict_langs=r[4], other_langs=r[5]) for r in R]
_idx = {}
for r in R:
    for a in r[6].split(';'):
        if a: _idx.setdefault(r[2], []).append((a, r[0]))
for c in _idx: _idx[c].sort(key=lambda x: -len(x[0]))
_rx = {c: [(re.compile(r'(?<![a-z])' + re.escape(re.sub(r'[^a-z0-9]+', ' ', a)) + r'(?![a-z])'), rid) for a, rid in v] for c, v in _idx.items()}
def assign(text, country):
    if not text or country not in _rx: return None
    t = ' ' + re.sub(r'[^a-z0-9]+', ' ', text.lower()) + ' '
    for rx, rid in _rx[country]:
        if rx.search(t): return rid
    return None
