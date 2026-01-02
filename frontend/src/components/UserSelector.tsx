import React, { useState } from 'react';
import { useUser } from '../context/UserContext';
import DeleteUserDialog from './DeleteUserDialog';

const UserSelector: React.FC = () => {
  const { users, selectedUser, setSelectedUser, refreshUsers } = useUser();
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [userToDelete, setUserToDelete] = useState<any>(null);

  const handleUserChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    const userId = parseInt(event.target.value);
    const user = users.find(u => u.id === userId);
    setSelectedUser(user || null);
  };

  const handleDeleteClick = (user: any, e: React.MouseEvent) => {
    e.stopPropagation();
    setUserToDelete(user);
    setShowDeleteDialog(true);
  };

  const handleDeleteConfirm = async () => {
    setShowDeleteDialog(false);
    await refreshUsers();
    // If deleted user was selected, clear selection
    if (selectedUser?.id === userToDelete?.id) {
      setSelectedUser(users.length > 0 ? users[0] : null);
    }
    setUserToDelete(null);
  };

  if (users.length === 0) {
    return (
      <div style={{
        padding: '10px 15px',
        backgroundColor: '#fff3cd',
        border: '1px solid #ffc107',
        borderRadius: '4px',
        fontSize: '14px'
      }}>
        No user profiles yet. Sync data to create a profile.
      </div>
    );
  }

  return (
    <>
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <label style={{ fontWeight: 'bold', fontSize: '14px' }}>Profile:</label>
        <select
          value={selectedUser?.id || ''}
          onChange={handleUserChange}
          style={{
            padding: '8px 12px',
            border: '2px solid #ddd',
            borderRadius: '4px',
            fontSize: '14px',
            minWidth: '200px',
            cursor: 'pointer'
          }}
        >
          {users.map(user => (
            <option key={user.id} value={user.id}>
              {user.name} ({user.tc_kimlik_masked})
            </option>
          ))}
        </select>
        
        {selectedUser && (
          <button
            onClick={(e) => handleDeleteClick(selectedUser, e)}
            title="Delete this profile's data"
            style={{
              padding: '8px 12px',
              border: '1px solid #d32f2f',
              borderRadius: '4px',
              backgroundColor: 'white',
              color: '#d32f2f',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: 'bold'
            }}
          >
            🗑️ Delete Data
          </button>
        )}
      </div>

      {showDeleteDialog && userToDelete && (
        <DeleteUserDialog
          user={userToDelete}
          onClose={() => {
            setShowDeleteDialog(false);
            setUserToDelete(null);
          }}
          onConfirm={handleDeleteConfirm}
        />
      )}
    </>
  );
};

export default UserSelector;

