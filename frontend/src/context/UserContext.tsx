import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

interface User {
  id: number;
  tc_kimlik_masked: string;
  name: string;
  created_at: string | null;
  last_sync_at: string | null;
}

interface UserContextType {
  users: User[];
  selectedUser: User | null;
  setSelectedUser: (user: User | null) => void;
  refreshUsers: () => Promise<void>;
  loading: boolean;
}

const UserContext = createContext<UserContextType | undefined>(undefined);

export const UserProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [users, setUsers] = useState<User[]>([]);
  const [selectedUser, setSelectedUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(false);

  const refreshUsers = async () => {
    setLoading(true);
    try {
      const response = await fetch('http://localhost:8000/api/users');
      if (response.ok) {
        const data = await response.json();
        setUsers(data);
        
        // Auto-select first user if none selected
        if (!selectedUser && data.length > 0) {
          setSelectedUser(data[0]);
          localStorage.setItem('selectedUserId', data[0].id.toString());
        }
      }
    } catch (error) {
      console.error('Failed to fetch users:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUsers();
    
    // Restore selected user from localStorage
    const savedUserId = localStorage.getItem('selectedUserId');
    if (savedUserId) {
      const userId = parseInt(savedUserId);
      const user = users.find(u => u.id === userId);
      if (user) {
        setSelectedUser(user);
      }
    }
  }, []);

  useEffect(() => {
    // Save selected user to localStorage
    if (selectedUser) {
      localStorage.setItem('selectedUserId', selectedUser.id.toString());
    }
  }, [selectedUser]);

  return (
    <UserContext.Provider value={{ users, selectedUser, setSelectedUser, refreshUsers, loading }}>
      {children}
    </UserContext.Provider>
  );
};

export const useUser = () => {
  const context = useContext(UserContext);
  if (!context) {
    throw new Error('useUser must be used within a UserProvider');
  }
  return context;
};

