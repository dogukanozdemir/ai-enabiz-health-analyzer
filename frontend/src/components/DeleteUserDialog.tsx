import React, { useState } from 'react';

interface User {
  id: number;
  name: string;
  tc_kimlik_masked: string;
}

interface DeleteUserDialogProps {
  user: User;
  onClose: () => void;
  onConfirm: () => void;
}

const DeleteUserDialog: React.FC<DeleteUserDialogProps> = ({ user, onClose, onConfirm }) => {
  const [isDeleting, setIsDeleting] = useState(false);

  const handleDelete = async () => {
    setIsDeleting(true);
    try {
      const response = await fetch(
        `http://localhost:8000/api/users/${user.id}/data?confirm=true`,
        { method: 'DELETE' }
      );

      if (response.ok) {
        onConfirm();
      } else {
        const error = await response.json();
        alert(`Failed to delete: ${error.detail}`);
      }
    } catch (error) {
      console.error('Delete error:', error);
      alert('Failed to delete user data');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0, 0, 0, 0.5)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 1000
    }}>
      <div style={{
        backgroundColor: 'white',
        padding: '30px',
        borderRadius: '8px',
        maxWidth: '500px',
        width: '90%',
        boxShadow: '0 4px 12px rgba(0,0,0,0.15)'
      }}>
        <h2 style={{ color: '#d32f2f', marginTop: 0 }}>⚠️ Delete User Data</h2>
        
        <div style={{
          backgroundColor: '#fff3cd',
          border: '1px solid #ffc107',
          padding: '15px',
          borderRadius: '4px',
          marginBottom: '20px'
        }}>
          <strong>Warning:</strong> This will permanently delete all health data for:
          <br />
          <strong>{user.name}</strong> ({user.tc_kimlik_masked})
        </div>

        <div style={{ marginBottom: '20px' }}>
          <p><strong>This will permanently delete:</strong></p>
          <ul>
            <li>All blood test results</li>
            <li>All imaging reports</li>
            <li>All AI analysis history</li>
            <li>All chat conversations</li>
            <li>All session data</li>
          </ul>
          <p style={{ color: '#d32f2f', fontWeight: 'bold', marginTop: '15px' }}>
            This action cannot be undone!
          </p>
        </div>

        <div style={{ 
          display: 'flex', 
          gap: '10px', 
          justifyContent: 'flex-end',
          marginTop: '25px'
        }}>
          <button
            onClick={onClose}
            disabled={isDeleting}
            style={{
              padding: '10px 24px',
              border: '1px solid #ddd',
              borderRadius: '4px',
              backgroundColor: 'white',
              cursor: isDeleting ? 'not-allowed' : 'pointer',
              fontSize: '16px',
              fontWeight: '500'
            }}
          >
            Cancel
          </button>
          <button
            onClick={handleDelete}
            disabled={isDeleting}
            style={{
              padding: '10px 24px',
              border: 'none',
              borderRadius: '4px',
              backgroundColor: isDeleting ? '#ccc' : '#d32f2f',
              color: 'white',
              cursor: isDeleting ? 'not-allowed' : 'pointer',
              fontSize: '16px',
              fontWeight: 'bold'
            }}
          >
            {isDeleting ? 'Deleting...' : 'Yes, Delete All Data'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default DeleteUserDialog;

