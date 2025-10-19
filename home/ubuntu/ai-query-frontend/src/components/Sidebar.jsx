import React from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { 
  Brain, 
  Upload, 
  Users, 
  MessageSquare, 
  Settings,
  ChevronRight,
  FileText,
  Shield
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

export const Sidebar = ({ activeSection, onSectionChange }) => {
  const { user } = useAuth();
  
  // Check if user has a specific role
  const hasRole = (roleName) => {
    return user?.roles?.some(role => role.name === roleName) || false;
  };

  const menuItems = [
    {
      id: 'query',
      label: 'Submit Query',
      icon: MessageSquare,
      description: 'Ask questions and get AI responses',
      roles: ['Student', 'Admin'],
      color: 'text-purple-600',
      bgColor: 'bg-purple-50'
    },
    {
      id: 'upload',
      label: 'Upload Files',
      icon: Upload,
      description: 'Upload documents and materials',
      roles: ['Admin'],
      color: 'text-orange-600',
      bgColor: 'bg-orange-50'
    },
    {
      id: 'users',
      label: 'User Management',
      icon: Users,
      description: 'Manage users and permissions',
      roles: ['Admin'],
      color: 'text-purple-600',
      bgColor: 'bg-purple-50'
    }
  ];

  // Filter menu items based on user roles
  const visibleMenuItems = menuItems.filter(item => 
    item.roles.some(role => hasRole(role))
  );

  return (
    <div className="w-64 bg-white/95 backdrop-blur-sm border-r border-purple-100 h-full flex flex-col shadow-lg">
      {/* Header */}
      <div className="p-4 border-b border-purple-100">
        <div className="flex items-center space-x-3">
          <div className="bg-gradient-to-br from-purple-500 to-pink-500 p-2 rounded-lg shadow-md">
            <Brain className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className="font-semibold bg-gradient-to-r from-purple-600 to-pink-600 bg-clip-text text-transparent">EduQuery AI</h2>
            <p className="text-xs text-gray-500">Smart Learning Hub</p>
          </div>
        </div>
      </div>

      {/* User Info */}
      <div className="p-4 border-b border-purple-100">
        <div className="flex items-center space-x-2 mb-2">
          <Shield className="h-4 w-4 text-gray-500" />
          <span className="text-sm font-medium text-gray-700">{user?.email}</span>
        </div>
        <div className="flex flex-wrap gap-1">
          {user?.roles?.map(role => (
            <span 
              key={role.id} 
              className="px-2 py-1 text-xs bg-gradient-to-r from-purple-100 to-pink-100 text-purple-700 rounded-full"
            >
              {role.name}
            </span>
          ))}
        </div>
      </div>

      {/* Navigation Menu */}
      <div className="flex-1 p-4 space-y-2">
        <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
          Navigation
        </h3>
        
        {visibleMenuItems.map(item => {
          const Icon = item.icon;
          const isActive = activeSection === item.id;
          
          return (
            <Button
              key={item.id}
              variant={isActive ? "default" : "ghost"}
              className={`w-full justify-start h-auto p-3 ${
                isActive 
                  ? 'bg-gradient-to-r from-purple-600 to-pink-600 text-white shadow-md' 
                  : 'hover:bg-purple-50 text-gray-700'
              }`}
              onClick={() => onSectionChange(item.id)}
            >
              <div className="flex items-center space-x-3 w-full">
                <div className={`p-1.5 rounded-md ${
                  isActive ? 'bg-white/20' : item.bgColor
                }`}>
                  <Icon className={`h-4 w-4 ${
                    isActive ? 'text-white' : item.color
                  }`} />
                </div>
                <div className="flex-1 text-left">
                  <div className="font-medium text-sm">{item.label}</div>
                  <div className={`text-xs ${
                    isActive ? 'text-purple-100' : 'text-gray-500'
                  }`}>
                    {item.description}
                  </div>
                </div>
                {!isActive && (
                  <ChevronRight className="h-4 w-4 text-gray-400" />
                )}
              </div>
            </Button>
          );
        })}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-purple-100">
        <div className="text-xs text-gray-500 text-center">
          <div className="flex items-center justify-center space-x-1 mb-1">
            <FileText className="h-3 w-3" />
            <span>Powered by AI</span>
          </div>
          <div>Learn • Discover • Excel</div>
        </div>
      </div>
    </div>
  );
};
