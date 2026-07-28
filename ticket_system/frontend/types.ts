
export type Role = 'admin' | 'technicien' | 'employe';
export type Priorite = 'critique' | 'majeur' | 'mineur';
export type Statut = 'ouvert' | 'en_cours' | 'ferme';
export type TypeNotification =
  | 'ticket_cree' | 'ticket_assigne' | 'statut_change' | 'commentaire'
  | 'validation_demandee' | 'ticket_valide' | 'ticket_refuse' | 'compte_cree';

export interface Departement {
  id: number;
  nom: string;
  telephone_local?: string;
  description?: string;
  nb_membres?: number;
  created_at: string;
}

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
  telephone?: string;
  departement?: Departement;
  avatar?: string;
  is_active?: boolean;
  created_at: string;
}

export interface Categorie {
  id: number;
  nom: string;
  description?: string;
  tickets_count: number;
  created_at: string;
}

export interface Commentaire {
  id: number;
  ticket: number;
  auteur: User;
  contenu: string;
  created_at: string;
}

export interface HistoriqueEntry {
  id: number;
  auteur: User;
  action: string;
  ancien_statut?: Statut;
  nouveau_statut?: Statut;
  created_at: string;
}

export interface Ticket {
  id: number;
  titre: string;
  description: string;
  priorite: Priorite;
  statut: Statut;
  categorie?: Categorie;
  createur: User;
  technicien?: User;
  fichier_joint?: string;
  validation_demandee: boolean;
  validation_demandee_le?: string;
  created_at: string;
  updated_at: string;
  ferme_le?: string;
  commentaires: Commentaire[];
  historique: HistoriqueEntry[];
}

export interface TicketListItem {
  id: number;
  titre: string;
  priorite: Priorite;
  statut: Statut;
  validation_demandee: boolean;
  createur_nom: string;
  technicien_nom?: string;
  categorie_nom?: string;
  created_at: string;
  updated_at: string;
  ferme_le?: string;
}

export interface Notification {
  id: number;
  ticket: number;
  ticket_titre: string;
  type_notif: TypeNotification;
  message: string;
  lu: boolean;
  created_at: string;
}

export interface Statistiques {
  total_tickets: number;
  tickets_ouverts: number;
  tickets_en_cours: number;
  tickets_en_attente_validation: number;
  tickets_fermes: number;
  tickets_critiques: number;
  tickets_majeurs: number;
  tickets_mineurs: number;
  total_utilisateurs: number;
  total_techniciens: number;
  total_departements: number;
  tickets_par_categorie: { nom: string; nb: number }[];
}

export interface LoginDto {
  username: string;
  password: string;
}


export interface UserCreateDto {
  username: string;
  email: string;
  password?: string; 
  first_name: string;
  last_name: string;
  role: Role;
  telephone?: string;
  departement?: number;
}

export interface CreateTicketDto {
  titre: string;
  description: string;
  priorite: Priorite;
  categorie_id?: number;
  fichier_joint?: File;
}

export interface UpdateTicketDto {
  titre?: string;
  description?: string;
  priorite?: Priorite;
  statut?: Statut;
  categorie_id?: number;
  technicien_id?: number;
}

export interface TicketFilters {
  statut?: Statut;
  priorite?: Priorite;
  categorie?: number;
  search?: string;
  page?: number;
}

export interface ApiResponse<T> {
  data: T;
  status: number;
}

export interface PaginatedResponse<T> {
  count: number;
  next?: string;
  previous?: string;
  results: T[];
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: User;
}
