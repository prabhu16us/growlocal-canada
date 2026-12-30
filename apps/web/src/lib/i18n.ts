export type Locale = "en" | "fr";

export const LABELS: Record<Locale, Record<string, string>> = {
  en: {
    clientLogin: "Client Login",
    getStarted: "Get Started",
    bookDemo: "Book a Demo",
    heroBadge: "Built for Canadian Plumbing & HVAC Contractors (2–10 Technicians)",
    heroTitle:
      "Know where your next customer comes from. Understand what turns them into revenue.",
    signOut: "Sign out",
  },
  fr: {
    clientLogin: "Connexion Client",
    getStarted: "Commencer",
    bookDemo: "Demander une démo",
    heroBadge: "Conçu pour les entrepreneurs canadiens en plomberie et CVAC (2–10 techniciens)",
    heroTitle:
      "Sachez d'où vient votre prochain client. Comprenez ce qui le transforme en revenus.",
    signOut: "Déconnexion",
  },
};
