-- init.sql
CREATE DATABASE IF NOT EXISTS shop;
USE shop;

CREATE TABLE IF NOT EXISTS `instruments` (
  `id_instrument` INT AUTO_INCREMENT PRIMARY KEY,
  `Name` VARCHAR(255) NOT NULL,
  `Type` VARCHAR(255) NOT NULL,
  `Image` VARCHAR(2000),
  `Description` TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

CREATE TABLE IF NOT EXISTS `orders` (
  `id_order` INT AUTO_INCREMENT PRIMARY KEY,
  `id_user` INT NOT NULL,
  `id_instrument` INT NOT NULL,
  `Date` DATE NOT NULL,
  FOREIGN KEY (`id_user`) REFERENCES `users`(`id_user`),
  FOREIGN KEY (`id_instrument`) REFERENCES `instruments`(`id_instrument`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

CREATE TABLE IF NOT EXISTS `users` (
  `id_user` INT AUTO_INCREMENT PRIMARY KEY,
  `Surname` VARCHAR(255) NOT NULL,
  `Name` VARCHAR(255) NOT NULL,
  `Phone` VARCHAR(255) NOT NULL,
  `TG_id` VARCHAR(255) NOT NULL,
  `Role` ENUM('admin','buyer') NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8;