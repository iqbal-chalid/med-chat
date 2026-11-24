class DoctorCardData {
  const DoctorCardData({
    required this.id,
    required this.name,
    required this.specialization,
    required this.clinicName,
    required this.yearsExperience,
    this.imageUrl,
    this.rating,
    this.reviewCount,
  });

  final String id;
  final String name;
  final String specialization;
  final String clinicName;
  final int yearsExperience;
  final String? imageUrl;
  final double? rating;
  final int? reviewCount;
}
