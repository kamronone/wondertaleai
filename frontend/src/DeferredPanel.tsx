import React from "react";
import type {Lang} from "./i18n";

const messages = {
  ru: {loading:"Загрузка раздела…", failed:"Раздел недоступен. Сохраните изменения и обновите страницу."},
  uz: {loading:"Bölim yuklanmoqda…", failed:"Bölim mavjud emas. Özgarışlarni saqlang va sahifani yangilang."},
  en: {loading:"Loading section…", failed:"Section unavailable. Save your changes and reload the page."}
};
type Props = {lang:Lang; children:React.ReactNode};
class PanelBoundary extends React.Component<Props,{failed:boolean}> {
  state = {failed:false};
  static getDerivedStateFromError() { return {failed:true}; }
  render() {
    if (this.state.failed) return <p className="notice" role="alert">{messages[this.props.lang].failed}</p>;
    return this.props.children;
  }
}
export function DeferredPanel({lang,children}:Props) {
  return <PanelBoundary lang={lang}>
    <React.Suspense fallback={<p className="notice" role="status">{messages[lang].loading}</p>}>
      {children}
    </React.Suspense>
  </PanelBoundary>;
}
