import React, { useState } from 'react';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { RegisterForm } from './components/auth/RegisterForm';
import { LoginForm } from './components/auth/LoginForm';
import { OTPForm } from './components/auth/OTPForm';
import { QueryInterface } from './components/QueryInterface';
import { Sidebar } from './components/Sidebar';
import { UserManagement } from './components/UserManagement';
import { FileUpload } from './components/FileUpload';
import { Loader2, Brain, LogOut } from 'lucide-react';
import { Button } from '@/components/ui/button';
import './App.css';

const AuthFlow = () => {
  const [currentView, setCurrentView] = useState('login'); // 'login', 'register', 'otp'
  const [registrationData, setRegistrationData] = useState(null);
  const [activeSection, setActiveSection] = useState('query');
  const { user, loading, isAuthenticated, logout } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100">
        <div className="text-center">
          <Loader2 className="h-8 w-8 animate-spin mx-auto mb-4 text-blue-600" />
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (isAuthenticated && user?.is_verified) {
    const renderContent = () => {
      switch (activeSection) {
        case 'query':
          return <QueryInterface />;
        case 'upload':
          return <FileUpload />;
        case 'users':
          return <UserManagement />;
        default:
          return <QueryInterface />;
      }
    };

    return (
      <div className="min-h-screen bg-gradient-to-br from-purple-50 via-pink-50 to-orange-50 flex">
        {/* Sidebar */}
        <Sidebar activeSection={activeSection} onSectionChange={setActiveSection} />
        
        {/* Main Content */}
        <div className="flex-1 flex flex-col">
          {/* Top Header */}
          <div className="bg-white/90 backdrop-blur-sm border-b border-purple-100 p-4 shadow-sm">
            <div className="flex justify-between items-center">
              <div className="text-sm text-gray-600">
                Welcome back, <span className="font-medium">{user.email}</span>
              </div>
              <Button variant="outline" size="sm" onClick={logout}>
                <LogOut className="h-4 w-4 mr-2" />
                Sign Out
              </Button>
            </div>
          </div>
          
          {/* Content Area */}
          <div className="flex-1 p-6 overflow-auto">
            {renderContent()}
          </div>
        </div>
      </div>
    );
  }

  const handleRegistrationSuccess = (data) => {
    setRegistrationData(data);
    setCurrentView('otp');
  };

  const handleOTPSuccess = () => {
    setCurrentView('login');
    setRegistrationData(null);
  };

  const handleLoginSuccess = () => {
    // This will be handled by the AuthContext
    // The component will re-render when isAuthenticated becomes true
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-purple-50 via-pink-50 to-orange-50 p-4">
      <div className="w-full max-w-md">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="bg-gradient-to-br from-purple-500 to-pink-500 p-4 rounded-full w-16 h-16 mx-auto mb-4 shadow-lg">
            <Brain className="h-8 w-8 text-white mx-auto" />
          </div>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent mb-2">EduQuery AI</h1>
          <p className="text-gray-600">Smart learning companion for instant answers</p>
        </div>

        {/* Auth Forms */}
        {currentView === 'login' && (
          <LoginForm
            onSuccess={handleLoginSuccess}
            onSwitchToRegister={() => setCurrentView('register')}
          />
        )}

        {currentView === 'register' && (
          <RegisterForm
            onSuccess={handleRegistrationSuccess}
            onSwitchToLogin={() => setCurrentView('login')}
          />
        )}

        {currentView === 'otp' && registrationData && (
          <OTPForm
            email={registrationData.email}
            otpForTesting={registrationData.otpForTesting}
            onSuccess={handleOTPSuccess}
            onBack={() => setCurrentView('register')}
          />
        )}

        {/* Footer */}
        <div className="text-center mt-8 text-sm text-gray-500">
          <p>Learn • Discover • Excel</p>
        </div>
      </div>
    </div>
  );
};

function App() {
  return (
    <AuthProvider>
      <AuthFlow />
    </AuthProvider>
  );
}

export default App;
