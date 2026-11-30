import {BookOpen,Bookmark,Library,CheckCircle2,ChevronDown,Settings2} from "lucide-react";
import type {Lang} from "./i18n";
import type {FamilyReadingPreferences} from "./reader_family_preferences";
import {familyReadingSummary} from "./family_reading_summary";
import "./parent-dashboard.css";
const copy={
 ru:{title:"Семейное чтение",desc:"Обзор библиотеки и настройки чтения",books:"Книги",progress:"В процессе",finished:"Дошли до конца",favorite:"Избранное",completion:"Книги, в которых достигнута последняя страница",snapshot:"Данные загруженной библиотеки, не отчёт по отдельным детям. Последняя страница не подтверждает полное прочтение.",stale:"Показаны последние доступные данные. Синхронизация может быть неполной.",settings:"Настройки на устройстве",games:"Игры и реакции героев",sound:"Фоновые звуки",note:"Настройки действуют на этом устройстве. Это не защищённая блокировка и не серверный родительский контроль.",error:"Не удалось сохранить настройку."},
 uz:{title:"Oilaviy oqiş",desc:"Kutubxona va oqiş sozlamalari",books:"Kitoblar",progress:"Jarayonda",finished:"Oxirgi sahifaga yetildi",favorite:"Sevimlilar",completion:"Oxirgi sahifasiga yetilgan kitoblar",snapshot:"Yuklangan kutubxona ma’lumotlari. Bu har bir bola uçun alohida hisobot emas. Oxirgi sahifa kitob töliq öqilganini tasdiqlamaydi.",stale:"Oxirgi mavjud ma’lumotlar körsatilgan. Sinxronlaş töliq bölmasligi mumkin.",settings:"Qurilma sozlamalari",games:"Öyinlar va qahramon javoblari",sound:"Fon tovşlari",note:"Sozlamalar şu qurilmada işlaydi. Bu himoyalangan bloklaş yoki serverdagi ota-ona nazorati emas.",error:"Sozlamani saqlab bölmadi."},
 en:{title:"Family reading",desc:"Library overview and reading settings",books:"Books",progress:"In progress",finished:"Final page reached",favorite:"Favorites",completion:"Books with the final page reached",snapshot:"Loaded library snapshot, not a report for each child. Reaching the final page does not prove a book was fully read.",stale:"Showing last available data. Synchronization may be incomplete.",settings:"Device settings",games:"Games and character reactions",sound:"Ambient sounds",note:"Settings apply on this device only. They are not a protected restriction or server-side parental control.",error:"Could not save the setting."}
} as const;
type Props={lang:Lang;books:Parameters<typeof familyReadingSummary>[0];stale:boolean;preferences:FamilyReadingPreferences;saveError:boolean;onToggle:(key:keyof FamilyReadingPreferences)=>void};
export default function ParentDashboard({lang,books,stale,preferences,saveError,onToggle}:Props){
 const t=copy[lang],stats=familyReadingSummary(books);
 const metrics=[{name:t.books,value:stats.books,Icon:Library},{name:t.progress,value:stats.inProgress,Icon:BookOpen},{name:t.finished,value:stats.finalPage,Icon:CheckCircle2},{name:t.favorite,value:stats.favorites,Icon:Bookmark}];
 return <details className="parent-dashboard">
 <summary><span className="parent-dashboard-icon"><BookOpen size={19} aria-hidden="true"/></span><span className="parent-dashboard-title"><strong>{t.title}</strong><small>{t.desc}</small></span><ChevronDown size={18} aria-hidden="true" className="parent-dashboard-chevron"/></summary>
 <div className="parent-dashboard-content">
 <div className="parent-dashboard-metrics">{metrics.map(({name,value,Icon})=><div key={name}><Icon size={16} aria-hidden="true"/><strong>{value}</strong><span>{name}</span></div>)}</div>
 {stats.books>0&&<div className="parent-dashboard-progress"><label><span>{t.completion}</span><strong>{stats.finalPage}/{stats.books}</strong><progress value={stats.finalPage} max={stats.books} aria-label={t.completion}/></label></div>}
 {stale&&<p role="status" className="parent-dashboard-stale">{t.stale}</p>}
 <p className="parent-dashboard-note">{t.snapshot}</p>
 <h3><Settings2 size={16} aria-hidden="true"/>{t.settings}</h3>
 <label className="parent-dashboard-setting"><span>{t.games}</span><input type="checkbox" checked={preferences.extraActivities} onChange={()=>onToggle("extraActivities")}/></label>
 <label className="parent-dashboard-setting"><span>{t.sound}</span><input type="checkbox" checked={preferences.ambientSoundAllowed} onChange={()=>onToggle("ambientSoundAllowed")}/></label>
 {saveError&&<p role="alert">{t.error}</p>}
 <p className="parent-dashboard-note">{t.note}</p>
 </div>
 </details>;
}
