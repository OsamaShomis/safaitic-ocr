import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../screens/home_screen.dart';
import '../screens/scanner_screen.dart';
import '../screens/alphabet_screen.dart';
import '../screens/developer_screen.dart';

/// Navigation Drawer with balanced styling and direct access to all modules
class AppDrawer extends StatelessWidget {
  final String currentRoute;

  const AppDrawer({
    super.key,
    required this.currentRoute,
  });

  @override
  Widget build(BuildContext context) {
    return Drawer(
      backgroundColor: AppTheme.background,
      child: Column(
        children: [
          // Drawer Header
          Container(
            width: double.infinity,
            padding: const EdgeInsets.only(top: 50, bottom: 24, left: 20, right: 20),
            decoration: const BoxDecoration(
              color: AppTheme.primaryDark,
              borderRadius: BorderRadius.only(
                bottomLeft: Radius.circular(24),
                bottomRight: Radius.circular(24),
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppTheme.accentGold.withValues(alpha: 0.2),
                        borderRadius: BorderRadius.circular(14),
                      ),
                      child: const Icon(
                        Icons.auto_awesome,
                        color: AppTheme.accentGold,
                        size: 28,
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(
                        color: Colors.white.withValues(alpha: 0.15),
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Text(
                        '100% OFFLINE AI',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 10,
                          fontWeight: FontWeight.bold,
                          letterSpacing: 0.8,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const Text(
                  'SAFAITIC OCR',
                  style: TextStyle(
                    fontFamily: 'Georgia',
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: Colors.white,
                    letterSpacing: 1.0,
                  ),
                ),
                const SizedBox(height: 4),
                const Text(
                  'منظومة التعرف الآلي على النقوش الصفائية',
                  style: TextStyle(
                    fontSize: 12,
                    color: AppTheme.accentGoldLight,
                    height: 1.4,
                  ),
                ),
              ],
            ),
          ),

          // Drawer Navigation Items
          Expanded(
            child: ListView(
              padding: const EdgeInsets.symmetric(vertical: 12, horizontal: 12),
              children: [
                _buildDrawerItem(
                  context,
                  icon: Icons.home_outlined,
                  activeIcon: Icons.home,
                  title: 'الرئيسية (Home)',
                  route: '/',
                  isActive: currentRoute == '/',
                  onTap: () {
                    Navigator.pop(context);
                    if (currentRoute != '/') {
                      Navigator.pushReplacement(
                        context,
                        MaterialPageRoute(builder: (_) => const HomeScreen()),
                      );
                    }
                  },
                ),
                _buildDrawerItem(
                  context,
                  icon: Icons.camera_enhance_outlined,
                  activeIcon: Icons.camera_enhance,
                  title: 'فحص النقوش (OCR Scanner)',
                  route: '/scanner',
                  isActive: currentRoute == '/scanner',
                  onTap: () {
                    Navigator.pop(context);
                    if (currentRoute != '/scanner') {
                      Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const ScannerScreen()),
                      );
                    }
                  },
                ),
                _buildDrawerItem(
                  context,
                  icon: Icons.sort_by_alpha_outlined,
                  activeIcon: Icons.sort_by_alpha,
                  title: 'أبجدية النقوش (Alphabet)',
                  route: '/alphabet',
                  isActive: currentRoute == '/alphabet',
                  onTap: () {
                    Navigator.pop(context);
                    if (currentRoute != '/alphabet') {
                      Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const AlphabetScreen()),
                      );
                    }
                  },
                ),
                const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  child: Divider(),
                ),
                _buildDrawerItem(
                  context,
                  icon: Icons.person_outline,
                  activeIcon: Icons.person,
                  title: 'عن المطور (About Developer)',
                  route: '/developer',
                  isActive: currentRoute == '/developer',
                  onTap: () {
                    Navigator.pop(context);
                    if (currentRoute != '/developer') {
                      Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const DeveloperScreen()),
                      );
                    }
                  },
                ),
                _buildDrawerItem(
                  context,
                  icon: Icons.info_outline,
                  activeIcon: Icons.info,
                  title: 'معلومات النموذج والنظام',
                  route: '/specs',
                  isActive: currentRoute == '/specs',
                  onTap: () {
                    Navigator.pop(context);
                    _showSpecsDialog(context);
                  },
                ),
              ],
            ),
          ),

          // Drawer Footer
          Container(
            padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 20),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                const Text(
                  'Version 1.0.0',
                  style: TextStyle(
                    fontSize: 12,
                    color: AppTheme.textMuted,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                Text(
                  'جامعة إب - Ibb University',
                  style: TextStyle(
                    fontSize: 11,
                    color: AppTheme.textMuted.withValues(alpha: 0.8),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildDrawerItem(
    BuildContext context, {
    required IconData icon,
    required IconData activeIcon,
    required String title,
    required String route,
    required bool isActive,
    required VoidCallback onTap,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 6),
      decoration: BoxDecoration(
        color: isActive ? AppTheme.primaryDark.withValues(alpha: 0.08) : Colors.transparent,
        borderRadius: BorderRadius.circular(12),
      ),
      child: ListTile(
        leading: Icon(
          isActive ? activeIcon : icon,
          color: isActive ? AppTheme.primaryDark : AppTheme.textMuted,
          size: 22,
        ),
        title: Text(
          title,
          style: TextStyle(
            fontSize: 14,
            fontWeight: isActive ? FontWeight.bold : FontWeight.w600,
            color: isActive ? AppTheme.primaryDark : AppTheme.textDark,
          ),
        ),
        trailing: isActive
            ? Container(
                width: 6,
                height: 6,
                decoration: const BoxDecoration(
                  color: AppTheme.accentGold,
                  shape: BoxShape.circle,
                ),
              )
            : null,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        onTap: onTap,
      ),
    );
  }

  void _showSpecsDialog(BuildContext context) {
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: AppTheme.surfaceCard,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        title: const Row(
          children: [
            Icon(Icons.memory, color: AppTheme.primaryDark, size: 24),
            SizedBox(width: 10),
            Text(
              'مواصفات الذكاء الاصطناعي',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: AppTheme.primaryDark),
            ),
          ],
        ),
        content: const Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('• النموذج المدمج: YOLOv8 Safaitic Super-Hybrid', style: TextStyle(fontSize: 13, height: 1.5)),
            Text('• عدد الفئات المدعومة: 28 فئة (أحرف صفائية كاملة)', style: TextStyle(fontSize: 13, height: 1.5)),
            Text('• الاستدلال: ONNX Runtime محلي 100% بدون إنترنت', style: TextStyle(fontSize: 13, height: 1.5)),
            Text('• المعالجة البصرية: حفظ نسبة أبعاد الحروف (Letterbox 640x640)', style: TextStyle(fontSize: 13, height: 1.5)),
            Text('• مصفوفة الترتيب: قراءة النقوش من اليمين لليسار (RTL)', style: TextStyle(fontSize: 13, height: 1.5)),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx),
            child: const Text('إغلاق', style: TextStyle(color: AppTheme.primaryDark, fontWeight: FontWeight.bold)),
          ),
        ],
      ),
    );
  }
}
