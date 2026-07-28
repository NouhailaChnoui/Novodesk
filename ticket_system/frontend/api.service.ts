

import type {
  AuthResponse, LoginDto, UserCreateDto, Departement,
  User, Ticket, TicketListItem, CreateTicketDto, UpdateTicketDto, TicketFilters,
  Categorie, Notification, Statistiques, PaginatedResponse
} from './types';

const API_BASE = 'http://localhost:8000/api';

class TokenManager {
  static getAccess(): string | null {
    return localStorage.getItem('access_token');
  }

  static getRefresh(): string | null {
    return localStorage.getItem('refresh_token');
  }

  static setTokens(access: string, refresh: string): void {
    localStorage.setItem('access_token', access);
    localStorage.setItem('refresh_token', refresh);
  }

  static clear(): void {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');
  }

  static setUser(user: User): void {
    localStorage.setItem('user', JSON.stringify(user));
  }

  static getUser(): User | null {
    const data = localStorage.getItem('user');
    return data ? JSON.parse(data) : null;
  }
}

async function http<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = TokenManager.getAccess();

  const headers: Record<string, string> = {
    ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers as Record<string, string> || {}),
  };

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return http<T>(endpoint, options);
    }
    TokenManager.clear();
    window.location.href = '/login';
    throw new Error('Session expirée');
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Erreur serveur' }));
    throw error;
  }

  if (response.status === 204) return null as T;
  return response.json();
}

async function refreshAccessToken(): Promise<boolean> {
  const refresh = TokenManager.getRefresh();
  if (!refresh) return false;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh }),
    });
    if (res.ok) {
      const data = await res.json();
      TokenManager.setTokens(data.access, refresh);
      return true;
    }
  } catch {}
  return false;
}

export const authService = {
  async login(dto: LoginDto): Promise<AuthResponse> {
    const data = await http<AuthResponse>('/auth/login/', {
      method: 'POST',
      body: JSON.stringify(dto),
    });
    TokenManager.setTokens(data.access, data.refresh);
    TokenManager.setUser(data.user);
    return data;
  },



  logout(): void {
    TokenManager.clear();
    window.location.href = '/login';
  },

  getCurrentUser(): User | null {
    return TokenManager.getUser();
  },

  isAuthenticated(): boolean {
    return !!TokenManager.getAccess();
  },
};

export const ticketService = {
  async list(filters: TicketFilters = {}): Promise<PaginatedResponse<TicketListItem>> {
    const params = new URLSearchParams();
    if (filters.statut) params.append('statut', filters.statut);
    if (filters.priorite) params.append('priorite', filters.priorite);
    if (filters.categorie) params.append('categorie', String(filters.categorie));
    if (filters.search) params.append('search', filters.search);
    if (filters.page) params.append('page', String(filters.page));
    const query = params.toString() ? `?${params}` : '';
    return http<PaginatedResponse<TicketListItem>>(`/tickets/${query}`);
  },

  async get(id: number): Promise<Ticket> {
    return http<Ticket>(`/tickets/${id}/`);
  },

  async create(dto: CreateTicketDto): Promise<Ticket> {
    const formData = new FormData();
    formData.append('titre', dto.titre);
    formData.append('description', dto.description);
    formData.append('priorite', dto.priorite);
    if (dto.categorie_id) formData.append('categorie_id', String(dto.categorie_id));
    if (dto.fichier_joint) formData.append('fichier_joint', dto.fichier_joint);
    return http<Ticket>('/tickets/', { method: 'POST', body: formData });
  },

  async update(id: number, dto: UpdateTicketDto): Promise<Ticket> {
    return http<Ticket>(`/tickets/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(dto),
    });
  },

  async delete(id: number): Promise<void> {
    return http<void>(`/tickets/${id}/`, { method: 'DELETE' });
  },

  async assigner(id: number, technicienId: number): Promise<Ticket> {
    return http<Ticket>(`/tickets/${id}/assigner/`, {
      method: 'POST',
      body: JSON.stringify({ technicien_id: technicienId }),
    });
  },

  async terminer(id: number): Promise<Ticket> {

    return http<Ticket>(`/tickets/${id}/terminer/`, { method: 'POST' });
  },

  async valider(id: number): Promise<Ticket> {
    return http<Ticket>(`/tickets/${id}/valider/`, { method: 'POST' });
  },

  async refuser(id: number, motif?: string): Promise<Ticket> {
    return http<Ticket>(`/tickets/${id}/refuser/`, {
      method: 'POST',
      body: JSON.stringify({ motif: motif || '' }),
    });
  },

  async fermer(id: number): Promise<Ticket> {
    return http<Ticket>(`/tickets/${id}/fermer/`, { method: 'POST' });
  },

  async historique(filters: TicketFilters = {}): Promise<PaginatedResponse<TicketListItem>> {
    const params = new URLSearchParams();
    if (filters.priorite) params.append('priorite', filters.priorite);
    if (filters.categorie) params.append('categorie', String(filters.categorie));
    if (filters.search) params.append('search', filters.search);
    if (filters.page) params.append('page', String(filters.page));
    const query = params.toString() ? `?${params}` : '';
    return http<PaginatedResponse<TicketListItem>>(`/tickets/historique/${query}`);
  },

  async commenter(id: number, contenu: string): Promise<Comment> {
    return http<Comment>(`/tickets/${id}/commenter/`, {
      method: 'POST',
      body: JSON.stringify({ contenu }),
    });
  },
};

export const userService = {
  async me(): Promise<User> {
    return http<User>('/users/me/');
  },

  async list(): Promise<User[]> {
    const res = await http<PaginatedResponse<User>>('/users/');
    return res.results;
  },

  async techniciens(): Promise<User[]> {
    return http<User[]>('/users/techniciens/');
  },

  async updateProfile(data: Partial<User>): Promise<User> {
    return http<User>('/users/update_profile/', {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  },

  async create(data: UserCreateDto): Promise<User> {

    return http<User>('/users/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  },

  async update(id: number, data: Partial<User> & { departement_id?: number | null }): Promise<User> {
    return http<User>(`/users/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  },

  async delete(id: number): Promise<void> {
    return http<void>(`/users/${id}/`, { method: 'DELETE' });
  },
};

export const departementService = {
  async list(): Promise<Departement[]> {
    const res = await http<PaginatedResponse<Departement>>('/departements/');
    return res.results;
  },

  async create(nom: string, telephone_local?: string, description?: string): Promise<Departement> {
    return http<Departement>('/departements/', {
      method: 'POST',
      body: JSON.stringify({ nom, telephone_local, description }),
    });
  },

  async update(id: number, data: Partial<Departement>): Promise<Departement> {
    return http<Departement>(`/departements/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  },

  async delete(id: number): Promise<void> {
    return http<void>(`/departements/${id}/`, { method: 'DELETE' });
  },
};

export const categorieService = {
  async list(): Promise<Categorie[]> {
    const res = await http<PaginatedResponse<Categorie>>('/categories/');
    return res.results;
  },

  async create(nom: string, description?: string): Promise<Categorie> {
    return http<Categorie>('/categories/', {
      method: 'POST',
      body: JSON.stringify({ nom, description }),
    });
  },

  async update(id: number, nom: string, description?: string): Promise<Categorie> {
    return http<Categorie>(`/categories/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify({ nom, description }),
    });
  },

  async delete(id: number): Promise<void> {
    return http<void>(`/categories/${id}/`, { method: 'DELETE' });
  },
};

export const notificationService = {
  async list(): Promise<PaginatedResponse<Notification>> {
    return http<PaginatedResponse<Notification>>('/notifications/');
  },

  async marquerLues(): Promise<void> {
    return http<void>('/notifications/marquer_lues/', { method: 'POST' });
  },

  async marquerLue(id: number): Promise<void> {
    return http<void>(`/notifications/${id}/marquer_lue/`, { method: 'POST' });
  },
};

export const statsService = {
  async get(): Promise<Statistiques> {
    return http<Statistiques>('/statistiques/');
  },
};

export { TokenManager };
