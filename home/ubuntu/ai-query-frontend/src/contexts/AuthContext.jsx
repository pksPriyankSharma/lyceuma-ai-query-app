import React, { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [loading, setLoading] = useState(true);

  // Configure axios defaults
  const API_BASE_URL = 'http://localhost:8000';
  
  useEffect(() => {
    if (token) {
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;
      fetchUserInfo();
    } else {
      setLoading(false);
    }
  }, [token]);

  const refreshUser = async () => {
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const response = await axios.get(`${API_BASE_URL}/auth/me`);
      setUser(response.data);
    } catch (error) {
      console.error("Failed to refresh user info:", error);
      logout();
    } finally {
      setLoading(false);
    }
  };

  const fetchUserInfo = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/auth/me`);
      setUser(response.data);
    } catch (error) {
      console.error('Failed to fetch user info:', error);
      logout();
    } finally {
      setLoading(false);
    }
  };

  const register = async (email, password) => {
    try {
      const response = await axios.post(`${API_BASE_URL}/auth/register`, {
        email,
        password
      });
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  };

  const verifyOTP = async (email, otpCode) => {
    try {
      const response = await axios.post(`${API_BASE_URL}/auth/verify-otp`, {
        email,
        otp_code: otpCode
      });
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  };

  const login = async (email, password) => {
    try {
      const response = await axios.post(`${API_BASE_URL}/auth/login`, {
        email,
        password
      });
      
      const { access_token } = response.data;
      setToken(access_token);
      localStorage.setItem('token', access_token);
      axios.defaults.headers.common['Authorization'] = `Bearer ${access_token}`;
      
      // Fetch user info after successful login
      await refreshUser();
      
      return response.data;
    } catch (error) {
      throw error.response?.data || error.message;
    }
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    localStorage.removeItem('token');
    delete axios.defaults.headers.common['Authorization'];
  };

  const submitQuery = async (query, attachments) => {
    try {
      const formData = new FormData();
      formData.append("query", query);
      if (attachments && attachments.length > 0) {
        for (let i = 0; i < attachments.length; i++) {
          formData.append("attachments", attachments[i]);
        }
      }
      const response = await axios.post(`${API_BASE_URL}/query/submit`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      return response.data;
    } catch (error) {
      console.error('Submit query error:', error);
      
      if (error.response) {
        // Server responded with error status
        const errorData = error.response.data;
        if (error.response.status === 401) {
          logout(); // Auto logout on authentication error
          throw { detail: 'Session expired. Please log in again.' };
        } else if (error.response.status === 403) {
          throw { detail: 'Access denied. You do not have permission to submit queries.' };
        } else if (error.response.status === 500) {
          throw { detail: 'Server error. Please try again later.' };
        } else {
          throw errorData || { detail: `Request failed with status ${error.response.status}` };
        }
      } else if (error.request) {
        // Network error
        throw { detail: 'Network error. Please check your connection and try again.' };
      } else {
        // Other error
        throw { detail: error.message || 'An unexpected error occurred.' };
      }
    }
  };

  const getAuthHeaders = () => {
    return {
      'Authorization': `Bearer ${token}`
    };
  };
  const value = {
    user,
    token,
    loading,
    register,
    verifyOTP,
    login,
    logout,
    submitQuery,
    getAuthHeaders,
    isAuthenticated: !!token && !!user,
    refreshUser
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};
